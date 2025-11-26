"""
Tools for searching PubMed and retrieving literature using NCBI E-utilities API.
"""
from typing import List, Dict, Any, Optional
import requests
import time
import xml.etree.ElementTree as ET
from urllib.parse import quote
from config.settings import settings


# Base URL for NCBI E-utilities
EUTILS_BASE_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"


def _esearch_pubmed(query: str, max_results: int = 20, retstart: int = 0) -> List[str]:
    """
    Use ESearch to get list of PubMed IDs (PMIDs) for a query.
    
    Args:
        query: PubMed search query
        max_results: Maximum number of results
        retstart: Starting index for pagination
        
    Returns:
        List of PMIDs as strings
    """
    search_url = f"{EUTILS_BASE_URL}/esearch.fcgi"
    
    params = {
        "db": "pubmed",
        "term": query,
        "retmax": max_results,
        "retstart": retstart,
        "retmode": "json",
        "sort": "relevance"  # Sort by relevance
    }
    
    try:
        response = requests.get(search_url, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()
        
        idlist = data.get("esearchresult", {}).get("idlist", [])
        return idlist
        
    except requests.exceptions.RequestException as e:
        print(f"[ERROR] ESearch request failed: {e}")
        return []
    except (KeyError, ValueError) as e:
        print(f"[ERROR] Failed to parse ESearch response: {e}")
        return []


def _parse_pubmed_xml(xml_content: str) -> List[Dict[str, Any]]:
    """
    Parse PubMed XML response and extract article information.
    
    Args:
        xml_content: XML string from EFetch
        
    Returns:
        List of article dictionaries
    """
    articles = []
    
    try:
        root = ET.fromstring(xml_content)
        
        for pubmed_article in root.findall(".//PubmedArticle"):
            article_data = {}
            
            # Extract PMID
            pmid_elem = pubmed_article.find(".//PMID")
            if pmid_elem is not None:
                article_data["pubmed_id"] = pmid_elem.text
            
            # Extract title
            title_elem = pubmed_article.find(".//ArticleTitle")
            if title_elem is not None:
                article_data["title"] = title_elem.text or ""
            else:
                article_data["title"] = ""
            
            # Extract abstract (can have multiple AbstractText elements)
            abstract_texts = pubmed_article.findall(".//AbstractText")
            if abstract_texts:
                abstract_parts = []
                for abs_text in abstract_texts:
                    text = abs_text.text or ""
                    label = abs_text.get("Label", "")
                    if label:
                        abstract_parts.append(f"{label}: {text}")
                    else:
                        abstract_parts.append(text)
                article_data["abstract"] = " ".join(abstract_parts)
            else:
                article_data["abstract"] = ""
            
            # Extract publication year
            pub_date = pubmed_article.find(".//PubDate")
            year = None
            if pub_date is not None:
                year_elem = pub_date.find("Year")
                if year_elem is not None and year_elem.text:
                    try:
                        year = int(year_elem.text)
                    except ValueError:
                        pass
            
            # Fallback to MedlineDate if Year not available
            if year is None:
                medline_date = pubmed_article.find(".//MedlineDate")
                if medline_date is not None and medline_date.text:
                    # Try to extract year from MedlineDate (format: "2024 Jan")
                    try:
                        year = int(medline_date.text.split()[0])
                    except (ValueError, IndexError):
                        pass
            
            article_data["year"] = year
            
            # Extract journal
            journal_elem = pubmed_article.find(".//Journal/Title")
            if journal_elem is not None:
                article_data["journal"] = journal_elem.text or ""
            else:
                article_data["journal"] = ""
            
            # Extract authors
            authors = []
            for author in pubmed_article.findall(".//Author"):
                last_name = author.findtext("LastName", "")
                first_name = author.findtext("ForeName", "")
                initials = author.findtext("Initials", "")
                
                if last_name:
                    if first_name:
                        author_name = f"{first_name} {last_name}"
                    elif initials:
                        author_name = f"{initials} {last_name}"
                    else:
                        author_name = last_name
                    authors.append(author_name)
            
            # Extract DOI
            doi = None
            article_id_list = pubmed_article.findall(".//ArticleId")
            for article_id in article_id_list:
                if article_id.get("IdType") == "doi":
                    doi = article_id.text
                    break
            
            # Extract MeSH terms
            mesh_terms = []
            for mesh in pubmed_article.findall(".//DescriptorName"):
                if mesh.text:
                    mesh_terms.append(mesh.text)
            
            # Build metadata
            article_data["metadata"] = {
                "authors": authors,
                "doi": doi,
                "mesh_terms": mesh_terms
            }
            
            articles.append(article_data)
            
    except ET.ParseError as e:
        print(f"[ERROR] Failed to parse XML: {e}")
        return []
    except Exception as e:
        print(f"[ERROR] Error parsing PubMed XML: {e}")
        return []
    
    return articles


def _efetch_pubmed(pmids: List[str]) -> List[Dict[str, Any]]:
    """
    Use EFetch to get full article details for a list of PMIDs.
    
    Args:
        pmids: List of PubMed IDs
        
    Returns:
        List of article dictionaries with full details
    """
    if not pmids:
        return []
    
    fetch_url = f"{EUTILS_BASE_URL}/efetch.fcgi"
    
    params = {
        "db": "pubmed",
        "id": ",".join(pmids),
        "retmode": "xml"
    }
    
    try:
        # Rate limiting: NCBI recommends no more than 3 requests per second without API key
        time.sleep(0.35)  # ~3 requests per second
        
        response = requests.get(fetch_url, params=params, timeout=30)
        response.raise_for_status()
        
        articles = _parse_pubmed_xml(response.text)
        return articles
        
    except requests.exceptions.RequestException as e:
        print(f"[ERROR] EFetch request failed: {e}")
        return []
    except Exception as e:
        print(f"[ERROR] Error in EFetch: {e}")
        return []


def search_pubmed(
    query: str,
    max_results: int = 20,
    retstart: int = 0,
    request_id: Optional[str] = None
) -> List[Dict[str, Any]]:
    """
    Search PubMed using NCBI E-utilities and return basic metadata for top N articles.
    
    This implementation uses:
    1. ESearch to find relevant PMIDs
    2. EFetch to retrieve full article details
    
    Args:
        query: PubMed search query (can include MeSH terms, keywords, etc.)
        max_results: Maximum number of results to return
        retstart: Starting index for pagination (0-based)
        request_id: Optional request ID for observability logging
        
    Returns:
        List of paper dictionaries with pubmed_id, title, abstract, year, journal, metadata
    """
    import time
    
    start_time = time.time()
    
    # Get request_id from context if not provided
    if not request_id:
        try:
            from agent_app.observability.request_tracker import RequestTracker
            request_id = RequestTracker.get_request_id()
        except:
            pass
    
    if not query or not query.strip():
        print("[WARN] Empty query provided")
        latency_ms = 0
        if request_id and settings.ENABLE_OBSERVABILITY:
            try:
                from agent_app.observability.request_tracker import RequestTracker
                RequestTracker.record_tool_call(
                    tool_name="search_pubmed",
                    latency_ms=latency_ms,
                    status="error",
                    error_message="Empty query"
                )
            except:
                pass
        return []
    
    print(f"[INFO] Searching PubMed for: {query}")
    
    try:
        # Step 1: Search for PMIDs
        pmids = _esearch_pubmed(query, max_results=max_results, retstart=retstart)
        
        if not pmids:
            print(f"[INFO] No results found for query: {query}")
            latency_ms = (time.time() - start_time) * 1000
            if request_id and settings.ENABLE_OBSERVABILITY:
                try:
                    from agent_app.observability.request_tracker import RequestTracker
                    RequestTracker.record_tool_call(
                        tool_name="search_pubmed",
                        latency_ms=latency_ms,
                        status="success",
                        args={"query": query[:100], "results": 0}
                    )
                except:
                    pass
            return []
        
        print(f"[INFO] Found {len(pmids)} PMIDs, fetching details...")
        
        # Step 2: Fetch full article details
        articles = _efetch_pubmed(pmids)
        
        # Add relevance score (decreasing for now, could be improved with actual relevance)
        for i, article in enumerate(articles):
            article["relevance_score"] = max(0.5, 1.0 - (i * 0.05))
        
        latency_ms = (time.time() - start_time) * 1000
        if request_id and settings.ENABLE_OBSERVABILITY:
            try:
                from agent_app.observability.request_tracker import RequestTracker
                RequestTracker.record_tool_call(
                    tool_name="search_pubmed",
                    latency_ms=latency_ms,
                    status="success",
                    args={"query": query[:100], "results": len(articles)}
                )
            except:
                pass
        
        print(f"[OK] Retrieved {len(articles)} articles from PubMed")
        
        return articles
        
    except Exception as e:
        latency_ms = (time.time() - start_time) * 1000
        if request_id and settings.ENABLE_OBSERVABILITY:
            try:
                from agent_app.observability.request_tracker import RequestTracker
                RequestTracker.record_tool_call(
                    tool_name="search_pubmed",
                    latency_ms=latency_ms,
                    status="error",
                    error_message=str(e)
                )
            except:
                pass
        raise


def fetch_pubmed_abstract(pubmed_id: str) -> Optional[Dict[str, Any]]:
    """
    Fetch full abstract and metadata for a specific PubMed ID.
    
    Args:
        pubmed_id: PubMed ID (PMID)
        
    Returns:
        Dict with full paper details, or None if not found
    """
    if not pubmed_id:
        return None
    
    articles = _efetch_pubmed([pubmed_id])
    
    if articles:
        return articles[0]
    
    return None

