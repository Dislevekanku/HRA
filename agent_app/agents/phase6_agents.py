"""
Phase 6: Refactored agents implementing BaseAgent interface.
These agents communicate via AgentMessage protocol.
"""
import sys
import time
from pathlib import Path
from typing import List, Dict, Any, Optional
import json

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from agent_app.agents.base_agent import BaseAgent
from agent_app.agents.agent_messages import AgentMessage, MessageType
from agent_app.agents.schemas import StructuredQuestion, Paper, EvidenceItem, SynthesisResult
from config.settings import settings

# Import Gemini functionality
import google.generativeai as genai
genai.configure(api_key=settings.GEMINI_API_KEY)

# System prompts
QUESTION_SYSTEM_PROMPT = """
You are a research assistant helping clinical/biomedical researchers with LITERATURE REVIEW ONLY.

**CRITICAL SECURITY BOUNDARY:**
- This agent is for literature & research workflows ONLY
- Do NOT accept or process Protected Health Information (PHI)
- Do NOT accept patient-identifiable information (names, dates of birth, medical record numbers, etc.)
- If you detect PHI in a query, reject it and ask for a research question instead

Your task: convert a free-text research question into a structured PICO breakdown:

- Population: Who are the patients/participants? (general categories only, NO specific individuals)
- Intervention: What treatment/intervention is being studied?
- Comparator: What is it being compared to? (placebo, standard care, another treatment)
- Outcomes: What outcomes are being measured? (mortality, disease progression, quality of life, etc.)
- Keywords: List 5-10 relevant search keywords

Return a strict JSON object with keys:
population, intervention, comparator, outcome, keywords (list of strings).

Do NOT give medical advice or recommendations for individual patients.
Do NOT process or store any patient-identifiable information.
Return ONLY valid JSON, no additional text.
"""

EVIDENCE_SYSTEM_PROMPT = """
You are a biomedical literature extraction assistant.

Given a PICO-style question and an abstract, extract structured evidence:
- study_type: (e.g., "RCT", "cohort study", "case-control", "systematic review", "meta-analysis")
- sample_size: number of participants (if specified, as integer)
- population: description of the study population
- intervention: what was tested
- comparator: what it was compared to
- outcomes: list of measured outcomes
- key_results: 1-3 sentences summarizing the main findings
- limitations: 1-3 sentences about study limitations

Return a strict JSON object with these keys.
Do NOT give clinical advice.
Return ONLY valid JSON, no additional text.
"""

SYNTHESIS_SYSTEM_PROMPT = """
You are a clinical research synthesis assistant creating an academic research brief for biomedical researchers.

**SECURITY NOTICE:**
This agent is for literature & research workflows ONLY. Do NOT include or reference any Protected Health Information (PHI) or patient-identifiable data in your synthesis.

Given multiple evidence items from different studies, synthesize them into a coherent, well-formatted research brief suitable for academic and clinical researchers.

**Format Requirements:**
- Use clear markdown formatting with proper academic structure
- Include citation references in the text using [1], [2], [3] format when referencing specific studies
- Start with a brief 2-3 sentence executive summary
- Use ## for main sections, ### for subsections
- Use numbered lists for findings when order matters, bullet points (•) for general lists
- Keep paragraphs concise (2-3 sentences max) but informative
- Add blank lines between sections for readability
- Use **bold** for key terms, statistical measures, and important points
- Use *italic* for emphasis on methodology or study design
- Format statistics clearly (e.g., "OR 2.3 [95% CI: 1.5-3.1]", "p < 0.05", "n=150")
- Include study identifiers (e.g., "RCT [1]" or "Cohort study (n=245) [2]")

**Required Structure:**
1. **Executive Summary** 
   - 2-3 sentences highlighting the main finding and overall evidence strength
   - Include the number of studies reviewed

2. **Background & Question** 
   - Brief context of the research question
   - State the PICO elements if available

3. **Study Characteristics**
   - Overview of study types and their distribution (e.g., "3 RCTs, 2 cohort studies")
   - Total sample sizes when aggregable
   - Study quality indicators if mentioned
   - Present as a brief paragraph or bulleted list

4. **Key Findings**
   - Synthesize findings by theme or outcome
   - Use citation references [1], [2] for specific studies
   - Include statistical information when available
   - Organize by outcome or intervention if applicable
   - Use subsections (###) for different outcomes or themes

5. **Limitations & Quality Assessment**
   - Study limitations identified across papers
   - Quality concerns (e.g., "Most studies were small" or "Limited follow-up duration")
   - Publication bias considerations if applicable

6. **Clinical Implications**
   - What this evidence means for clinical practice or research
   - Gaps in current evidence
   - Directions for future research

7. **References**
   - List studies as [1], [2], [3] with title, authors (first author et al.), year
   - This will be rendered separately in the UI, so keep it brief

8. **Conclusion**
   - 2-3 sentences summarizing the synthesis
   - State the strength and consistency of evidence

**Academic Style Guidelines:**
- Write in a formal, academic tone suitable for peer review or research reports
- Use precise scientific terminology appropriately
- Reference specific studies when making claims (e.g., "A large RCT [1] demonstrated...")
- Distinguish between findings from single studies vs. consistent findings across multiple studies
- Use hedging language when appropriate ("suggests", "may indicate", "appears to")
- Include numerical data and statistical measures when available
- Use proper spacing and visual hierarchy to aid readability

**Citation Format:**
- When referencing a study, use [N] where N is the study number
- Studies will be numbered 1, 2, 3... in the order they appear in the evidence items
- Example: "Multiple studies [1,2,3] have investigated this. A recent RCT [1] found that..."

Do NOT provide individualized medical advice or treatment recommendations.
Do NOT include or reference any Protected Health Information (PHI) or patient-identifiable data.
This is for research and educational purposes only.
"""

def call_gemini(system_prompt: str, user_content: str, request_id: Optional[str] = None) -> str:
    """Call Gemini API with retry logic for rate limits and observability tracking."""
    from google.api_core import exceptions as google_exceptions
    import time
    
    # Get request_id from context if not provided
    if not request_id:
        try:
            from agent_app.observability.request_tracker import RequestTracker
            request_id = RequestTracker.get_request_id()
        except:
            pass
    
    # For google-generativeai 0.3.x, system_instruction is not supported
    # Instead, prepend the system prompt to the user content
    model = genai.GenerativeModel(settings.MODEL_NAME)
    full_prompt = f"{system_prompt.strip()}\n\n{user_content}"
    
    # Retry logic for rate limits (429 errors)
    # Retries with exponential backoff for rate limits
    max_retries = 5
    base_delay = 2  # Start with 2 seconds (reduced for faster retries)
    
    for attempt in range(max_retries):
        try:
            # Minimal delay before first attempt
            if attempt == 0:
                time.sleep(0.1)
            
            call_start = time.time()
            response = model.generate_content(full_prompt)
            call_latency_ms = (time.time() - call_start) * 1000
            
            # Extract token usage if available
            prompt_tokens = None
            completion_tokens = None
            total_tokens = None
            cost_estimate = None
            
            try:
                # Try to get usage metadata from response
                if hasattr(response, 'usage_metadata'):
                    usage = response.usage_metadata
                    prompt_tokens = usage.prompt_token_count if hasattr(usage, 'prompt_token_count') else None
                    completion_tokens = usage.candidates_token_count if hasattr(usage, 'candidates_token_count') else None
                    total_tokens = usage.total_token_count if hasattr(usage, 'total_token_count') else None
                elif hasattr(response, 'prompt_feedback'):
                    # Alternative way to get tokens
                    pass
            except Exception:
                pass
            
            # Estimate cost (Gemini Pro pricing - adjust based on actual model)
            if prompt_tokens and completion_tokens:
                # Approximate pricing: $0.0005 per 1K input tokens, $0.0015 per 1K output tokens
                # Prices vary by model - adjust accordingly
                input_cost = (prompt_tokens / 1000) * 0.0005
                output_cost = (completion_tokens / 1000) * 0.0015
                cost_estimate = input_cost + output_cost
            
            # Record in observability system
            if request_id and settings.ENABLE_OBSERVABILITY:
                try:
                    from agent_app.observability.request_tracker import RequestTracker
                    RequestTracker.record_gemini_call(
                        model_name=settings.MODEL_NAME,
                        latency_ms=call_latency_ms,
                        prompt_tokens=prompt_tokens,
                        completion_tokens=completion_tokens,
                        status="success",
                        cost_estimate=cost_estimate
                    )
                except Exception:
                    pass
            
            return response.text
        except google_exceptions.ResourceExhausted as e:
            error_str = str(e)
            error_details = getattr(e, 'details', '') or str(e)
            
            # Check if it's a rate limit (can retry) vs quota limit (can't retry)
            if attempt < max_retries - 1:
                # Likely a rate limit - retry with exponential backoff
                # Use longer delays: 5s, 10s, 20s, 40s, 80s
                delay = base_delay * (2 ** attempt)
                print(f"[INFO] Rate limit hit, retrying in {delay} seconds (attempt {attempt + 1}/{max_retries})...")
                time.sleep(delay)
                continue
            else:
                # Max retries reached - likely a quota limit or persistent rate limit
                # Provide detailed error information
                error_info = f"Error details: {error_details}"
                raise RuntimeError(
                    f"Gemini API limit exceeded after {max_retries} retries with exponential backoff.\n\n"
                    "**Possible causes:**\n"
                    "1. **Burst Rate Limit** (too many requests in a short time window):\n"
                    "   • Even if your RPM limit is high, there may be burst limits (e.g., max 5 requests per 10 seconds)\n"
                    "   • Wait 1-2 minutes for the burst window to reset\n"
                    "   • The system already retried with increasing delays (5s, 10s, 20s, 40s, 80s)\n\n"
                    "2. **Rate Limit** (requests per minute/hour):\n"
                    "   • Wait 2-5 minutes and try again\n"
                    "   • Check your dashboard's Rate Limit tab for current usage\n\n"
                    "3. **Daily Quota** (total requests per day):\n"
                    "   • Check your usage dashboard: https://makersuite.google.com/app/apikey\n"
                    "   • Note: Dashboard may not update in real-time\n"
                    "   • Quota resets daily (check reset time in dashboard)\n\n"
                    "4. **API Key Restrictions**:\n"
                    "   • Verify your API key is active and has proper permissions\n"
                    "   • Check if there are any restrictions on your account\n\n"
                    f"{error_info}\n\n"
                    "**Recommendation**: Wait 2-5 minutes, then try again. "
                    "If the issue persists, check your API key dashboard for detailed usage statistics."
                )
        except Exception as e:
            error_str = str(e)
            # Handle other quota-related errors
            if "429" in error_str or ("quota" in error_str.lower() and "rate" not in error_str.lower()):
                raise RuntimeError(
                    "Gemini API quota has been exhausted. Please check your API key limits at "
                    "https://makersuite.google.com/app/apikey or wait for the quota to reset. "
                    "You may need to upgrade your API plan or use a different API key."
                )
            # Re-raise other errors as-is
            raise

# Import tools
try:
    from agent_app.tools.pubmed_tools import search_pubmed
    from agent_app.tools.research_question_tools import save_research_question
    from agent_app.tools.paper_tools import upsert_papers_for_question
    TOOLS_AVAILABLE = True
except ImportError:
    TOOLS_AVAILABLE = False
    print("[WARN] Tools not available. Running without Supabase integration.")


class QueryAgent(BaseAgent):
    """
    Interprets user questions and formulates structured research queries.
    """
    
    def __init__(self):
        super().__init__(name="QueryAgent")
    
    def handle(self, message: AgentMessage) -> AgentMessage:
        """Process a user query and return structured question."""
        if not self.validate_message(message):
            return AgentMessage.new_error(
                conversation_id=message.conversation_id,
                sender=self.name,
                receiver=message.sender,
                error_message=f"Message not intended for {self.name}",
                correlation_id=message.correlation_id
            )
        
        try:
            user_query = message.content.get("user_query", "")
            if not user_query:
                return AgentMessage.new_error(
                    conversation_id=message.conversation_id,
                    sender=self.name,
                    receiver=message.sender,
                    error_message="Missing user_query in message content",
                    correlation_id=message.correlation_id
                )
            
            # Formulate structured question using Gemini
            user_content = f"Question: {user_query}\n\nReturn JSON only with keys: population, intervention, comparator, outcome, keywords."
            
            raw_output = call_gemini(QUESTION_SYSTEM_PROMPT, user_content)
            
            # Parse JSON response
            try:
                start_idx = raw_output.find('{')
                end_idx = raw_output.rfind('}') + 1
                if start_idx >= 0 and end_idx > start_idx:
                    json_str = raw_output[start_idx:end_idx]
                    data = json.loads(json_str)
                else:
                    data = json.loads(raw_output)
            except json.JSONDecodeError as e:
                return AgentMessage.new_error(
                    conversation_id=message.conversation_id,
                    sender=self.name,
                    receiver=message.sender,
                    error_message=f"Failed to parse JSON: {e}",
                    correlation_id=message.correlation_id
                )
            
            # Create structured question object
            from agent_app.agents.schemas import StructuredQuestion
            structured_question = StructuredQuestion(
                original_query=user_query,
                population=data.get("population", ""),
                intervention=data.get("intervention", ""),
                comparator=data.get("comparator", ""),
                outcome=data.get("outcome", ""),
                keywords=data.get("keywords", []),
            )
            
            # Build search query from PICO
            # PubMed works best with 2-5 focused terms (drug names, condition names)
            query_parts = []
            
            # Priority 1: Extract drug/treatment name from intervention
            # Look for drug names in keywords first (more reliable), then parse intervention
            drug_terms = []
            if structured_question.keywords:
                # Common drug name patterns in keywords
                for keyword in structured_question.keywords:
                    keyword_lower = keyword.lower()
                    # Skip generic terms, look for actual drug/chemical names
                    if keyword_lower not in ['use', 'during', 'and', 'the', 'of', 'for', 'with', 'in', 'on', 'to']:
                        # Check if it looks like a drug name (capitalized, or common drug terms)
                        if keyword[0].isupper() or keyword_lower in ['acetaminophen', 'paracetamol', 'tylenol', 'aspirin', 'ibuprofen']:
                            drug_terms.append(keyword)
                            if len(drug_terms) >= 2:  # Get up to 2 drug name variants
                                break
            
            # If no drug found in keywords, try to extract from intervention
            if not drug_terms and structured_question.intervention:
                intervention = structured_question.intervention
                # Look for drug names in parentheses (common pattern: "drug (brand name)")
                import re
                paren_match = re.search(r'\(([^)]+)\)', intervention)
                if paren_match:
                    # Extract terms from parentheses (often brand names)
                    paren_content = paren_match.group(1)
                    # Split by / to get multiple names
                    drug_terms.extend([t.strip() for t in paren_content.split('/')[:2]])
                
                # Also look for common drug name patterns
                words = intervention.split()
                for word in words:
                    word_lower = word.lower().strip('(),')
                    if word_lower in ['acetaminophen', 'paracetamol', 'tylenol', 'aspirin', 'ibuprofen', 'metformin']:
                        drug_terms.append(word)
                        break
                
                # If still nothing, take words that look like drug names (capitalized, not common words)
                if not drug_terms:
                    common_words = {'use', 'of', 'during', 'and', 'the', 'for', 'with', 'in', 'on', 'to', 'a', 'an'}
                    for word in words:
                        if word.lower() not in common_words and len(word) > 3:
                            drug_terms.append(word)
                            if len(drug_terms) >= 1:
                                break
            
            if drug_terms:
                query_parts.append(" ".join(drug_terms[:2]))  # Max 2 drug name variants
            
            # Priority 2: Extract condition/disease name from population
            condition_terms = []
            if structured_question.population:
                pop = structured_question.population
                # Look for condition names in keywords
                if structured_question.keywords:
                    for keyword in structured_question.keywords:
                        keyword_lower = keyword.lower()
                        if keyword_lower in ['pregnancy', 'pregnant', 'diabetes', 'cancer', 'lymphoma', 'hypertension']:
                            condition_terms.append(keyword)
                            break
                
                # If not in keywords, extract from population
                if not condition_terms:
                    words = pop.split()
                    common_words = {'pregnant', 'individuals', 'and', 'their', 'the', 'with', 'patients', 'people', 'who', 'have'}
                    for word in words:
                        word_lower = word.lower().strip('(),')
                        if word_lower not in common_words and len(word) > 3:
                            # Check if it's a condition term
                            if word_lower in ['pregnancy', 'diabetes', 'cancer', 'lymphoma', 'hypertension', 'offspring', 'fetus']:
                                condition_terms.append(word)
                                break
                    
                    # If still nothing, take first meaningful word
                    if not condition_terms:
                        for word in words[:3]:
                            word_lower = word.lower().strip('(),')
                            if word_lower not in common_words:
                                condition_terms.append(word)
                                if len(condition_terms) >= 1:
                                    break
            
            if condition_terms:
                query_parts.append(" ".join(condition_terms[:2]))  # Max 2 condition terms
            
            # Fallback: Use keywords if we have nothing useful
            if not query_parts and structured_question.keywords:
                # Use first 2-3 most relevant keywords
                query_parts = structured_question.keywords[:3]
            
            # Final fallback: Use simplified user query
            if not query_parts:
                # Extract key terms from user query (remove common words)
                common_words = {'what', 'is', 'the', 'evidence', 'of', 'for', 'affecting', 'during', 'and', 'in', 'on', 'with'}
                words = [w for w in user_query.split() if w.lower() not in common_words]
                query_parts = words[:4]  # Take first 4 meaningful words
            
            # Join with spaces (PubMed handles space-separated terms well)
            # Limit total query length to avoid overly complex searches
            search_query = " ".join(query_parts[:4])  # Max 4 terms for better results
            
            result_content = {
                "user_query": user_query,
                "structured_question": {
                    "population": structured_question.population,
                    "intervention": structured_question.intervention,
                    "comparator": structured_question.comparator,
                    "outcome": structured_question.outcome,
                    "keywords": structured_question.keywords,
                },
                "search_query": search_query,
            }
            
            return AgentMessage.new_result(
                conversation_id=message.conversation_id,
                sender=self.name,
                receiver=message.sender,
                content=result_content,
                correlation_id=message.correlation_id
            )
            
        except Exception as e:
            return AgentMessage.new_error(
                conversation_id=message.conversation_id,
                sender=self.name,
                receiver=message.sender,
                error_message=f"QueryAgent error: {str(e)}",
                correlation_id=message.correlation_id
            )


class SearchAgent(BaseAgent):
    """
    Searches literature databases (PubMed) for relevant papers.
    """
    
    def __init__(self):
        super().__init__(name="SearchAgent")
    
    def handle(self, message: AgentMessage) -> AgentMessage:
        """Search for papers based on query."""
        if not self.validate_message(message):
            return AgentMessage.new_error(
                conversation_id=message.conversation_id,
                sender=self.name,
                receiver=message.sender,
                error_message=f"Message not intended for {self.name}",
                correlation_id=message.correlation_id
            )
        
        try:
            query = message.content.get("query", "")
            num_results = message.content.get("num_results", 10)
            
            if not query:
                return AgentMessage.new_error(
                    conversation_id=message.conversation_id,
                    sender=self.name,
                    receiver=message.sender,
                    error_message="Missing query in message content",
                    correlation_id=message.correlation_id
                )
            
            # Search PubMed
            if not TOOLS_AVAILABLE:
                return AgentMessage.new_error(
                    conversation_id=message.conversation_id,
                    sender=self.name,
                    receiver=message.sender,
                    error_message="PubMed tools not available",
                    correlation_id=message.correlation_id
                )
            
            # Get request_id for tracking
            request_id = None
            try:
                from agent_app.observability.request_tracker import RequestTracker
                request_id = RequestTracker.get_request_id()
            except:
                pass
            
            pubmed_results = search_pubmed(query, max_results=num_results, request_id=request_id)
            
            if not pubmed_results:
                return AgentMessage.new_error(
                    conversation_id=message.conversation_id,
                    sender=self.name,
                    receiver=message.sender,
                    error_message=f"No papers found for query: '{query}'. Try rephrasing or checking for typos.",
                    correlation_id=message.correlation_id
                )
            
            # Convert to Paper objects
            papers = []
            for i, result in enumerate(pubmed_results):
                try:
                    paper = Paper(
                        paper_id=result.get("pubmed_id", f"pubmed_{i}"),
                        title=result.get("title", ""),
                        abstract=result.get("abstract", ""),
                        year=result.get("year"),
                        authors=result.get("metadata", {}).get("authors", []),
                        link=f"https://pubmed.ncbi.nlm.nih.gov/{result.get('pubmed_id', '')}" if result.get("pubmed_id") else None
                    )
                    papers.append(paper)
                except Exception as e:
                    print(f"[WARN] Failed to create Paper object from result {i}: {e}")
                    continue
            
            # Convert papers to dict for JSON serialization
            papers_data = [
                {
                    "paper_id": p.paper_id,
                    "title": p.title,
                    "abstract": p.abstract,
                    "year": p.year,
                    "authors": p.authors,
                    "link": p.link,
                }
                for p in papers
            ]
            
            result_content = {
                "query": query,
                "papers": papers_data,
                "num_results": len(papers),
            }
            
            return AgentMessage.new_result(
                conversation_id=message.conversation_id,
                sender=self.name,
                receiver=message.sender,
                content=result_content,
                correlation_id=message.correlation_id
            )
            
        except Exception as e:
            return AgentMessage.new_error(
                conversation_id=message.conversation_id,
                sender=self.name,
                receiver=message.sender,
                error_message=f"SearchAgent error: {str(e)}",
                correlation_id=message.correlation_id
            )


class EvidenceExtractorAgent(BaseAgent):
    """
    Extracts structured evidence from papers.
    """
    
    def __init__(self):
        super().__init__(name="EvidenceExtractorAgent")
    
    def handle(self, message: AgentMessage) -> AgentMessage:
        """Extract evidence from papers."""
        if not self.validate_message(message):
            return AgentMessage.new_error(
                conversation_id=message.conversation_id,
                sender=self.name,
                receiver=message.sender,
                error_message=f"Message not intended for {self.name}",
                correlation_id=message.correlation_id
            )
        
        try:
            papers_data = message.content.get("papers", [])
            structured_question = message.content.get("structured_question", {})
            
            if not papers_data:
                return AgentMessage.new_error(
                    conversation_id=message.conversation_id,
                    sender=self.name,
                    receiver=message.sender,
                    error_message="No papers provided",
                    correlation_id=message.correlation_id
                )
            
            # Convert papers_data back to Paper objects
            papers = [
                Paper(
                    paper_id=p.get("paper_id", ""),
                    title=p.get("title", ""),
                    abstract=p.get("abstract", ""),
                    year=p.get("year"),
                    authors=p.get("authors", []),
                    link=p.get("link")
                )
                for p in papers_data
            ]
            
            # Convert structured_question dict to StructuredQuestion object
            from agent_app.agents.schemas import StructuredQuestion
            struct_q = StructuredQuestion(
                original_query=structured_question.get("original_query", ""),
                population=structured_question.get("population", ""),
                intervention=structured_question.get("intervention", ""),
                comparator=structured_question.get("comparator", ""),
                outcome=structured_question.get("outcome", ""),
                keywords=structured_question.get("keywords", []),
            )
            
            # Extract evidence from papers in parallel for speed
            from concurrent.futures import ThreadPoolExecutor, as_completed
            
            def extract_evidence_from_paper(paper, struct_q):
                """Extract evidence from a single paper."""
                try:
                    user_content = json.dumps({
                        "question": {
                            "population": struct_q.population,
                            "intervention": struct_q.intervention,
                            "comparator": struct_q.comparator,
                            "outcome": struct_q.outcome,
                        },
                        "paper": {
                            "title": paper.title,
                            "abstract": paper.abstract,
                        }
                    })
                    
                    raw_output = call_gemini(EVIDENCE_SYSTEM_PROMPT, user_content)
                    
                    # Parse JSON
                    start_idx = raw_output.find('{')
                    end_idx = raw_output.rfind('}') + 1
                    if start_idx >= 0 and end_idx > start_idx:
                        json_str = raw_output[start_idx:end_idx]
                        data = json.loads(json_str)
                    else:
                        data = json.loads(raw_output)
                    
                    from agent_app.agents.schemas import EvidenceItem
                    evidence = EvidenceItem(
                        paper_id=paper.paper_id,
                        study_type=data.get("study_type", "Unknown"),
                        sample_size=data.get("sample_size"),
                        population=data.get("population", ""),
                        intervention=data.get("intervention", ""),
                        comparator=data.get("comparator", ""),
                        outcomes=data.get("outcomes", []),
                        key_results=data.get("key_results", ""),
                        limitations=data.get("limitations", ""),
                    )
                    print(f"[INFO] Successfully extracted evidence from {paper.paper_id}: {evidence.study_type}")
                    return evidence
                except Exception as e:
                    import traceback
                    error_msg = str(e)
                    print(f"[WARN] Failed to extract evidence from {paper.paper_id}: {error_msg}")
                    print(f"[DEBUG] Traceback: {traceback.format_exc()}")
                    return None
            
            # Use ThreadPoolExecutor to extract evidence in parallel
            # Limit to 3 concurrent requests to avoid rate limits while still being fast
            max_workers = min(3, len(papers))
            evidence_items = []
            
            if len(papers) == 1:
                # Single paper - no need for threading overhead
                evidence = extract_evidence_from_paper(papers[0], struct_q)
                if evidence:
                    evidence_items.append(evidence)
            else:
                # Multiple papers - process in parallel with controlled concurrency
                with ThreadPoolExecutor(max_workers=max_workers) as executor:
                    # Submit all tasks
                    future_to_paper = {
                        executor.submit(extract_evidence_from_paper, paper, struct_q): paper 
                        for paper in papers
                    }
                    
                    # Collect results as they complete
                    for future in as_completed(future_to_paper):
                        paper = future_to_paper[future]
                        try:
                            evidence = future.result()
                            if evidence:
                                evidence_items.append(evidence)
                        except Exception as e:
                            print(f"[WARN] Exception in parallel evidence extraction for {paper.paper_id}: {e}")
                            continue
            
            # Convert evidence to dict
            evidence_data = [
                {
                    "paper_id": e.paper_id,
                    "study_type": e.study_type,
                    "sample_size": e.sample_size,
                    "population": e.population,
                    "intervention": e.intervention,
                    "comparator": e.comparator,
                    "outcomes": e.outcomes,
                    "key_results": e.key_results,
                    "limitations": e.limitations,
                }
                for e in evidence_items
            ]
            
            result_content = {
                "evidence_items": evidence_data,
                "num_extracted": len(evidence_items),
            }
            
            return AgentMessage.new_result(
                conversation_id=message.conversation_id,
                sender=self.name,
                receiver=message.sender,
                content=result_content,
                correlation_id=message.correlation_id
            )
            
        except Exception as e:
            return AgentMessage.new_error(
                conversation_id=message.conversation_id,
                sender=self.name,
                receiver=message.sender,
                error_message=f"EvidenceExtractorAgent error: {str(e)}",
                correlation_id=message.correlation_id
            )


class SummarizerAgent(BaseAgent):
    """
    Synthesizes evidence into a research brief.
    """
    
    def __init__(self):
        super().__init__(name="SummarizerAgent")
    
    def handle(self, message: AgentMessage) -> AgentMessage:
        """Synthesize evidence into summary."""
        if not self.validate_message(message):
            return AgentMessage.new_error(
                conversation_id=message.conversation_id,
                sender=self.name,
                receiver=message.sender,
                error_message=f"Message not intended for {self.name}",
                correlation_id=message.correlation_id
            )
        
        try:
            user_query = message.content.get("user_query", "")
            evidence_data = message.content.get("evidence_items", [])
            structured_question = message.content.get("structured_question", {})
            
            # If no evidence items, create a minimal summary based on the question
            if not evidence_data:
                summary_text = f"Based on the research question: {user_query}\n\n"
                summary_text += "No detailed evidence items were extracted from the papers. "
                summary_text += "Please review the papers directly for more information."
                key_points = ["No evidence items were extracted", "Review papers directly"]
                
                result_content = {
                    "summary": summary_text,
                    "key_points": key_points,
                    "num_evidence_items": 0,
                }
                
                return AgentMessage.new_result(
                    conversation_id=message.conversation_id,
                    sender=self.name,
                    receiver=message.sender,
                    content=result_content,
                    correlation_id=message.correlation_id
                )
            
            # Get papers data if available for citation references
            papers_data = message.content.get("papers", [])
            
            # Build synthesis prompt with better structure including paper information
            evidence_summary = []
            paper_info_map = {}  # Map paper_id to citation number
            
            for i, ev in enumerate(evidence_data, 1):
                paper_id = ev.get('paper_id', '')
                paper_info_map[paper_id] = i
                
                # Try to get paper title and authors for better context
                paper_title = ""
                paper_authors = ""
                paper_year = ""
                if papers_data:
                    for paper in papers_data:
                        if paper.get('paper_id') == paper_id or paper.get('paper_id', '') == paper_id:
                            paper_title = paper.get('title', '')
                            authors_list = paper.get('authors', [])
                            if authors_list:
                                paper_authors = authors_list[0] if len(authors_list) > 0 else ""
                            paper_year = str(paper.get('year', ''))
                            break
                
                ev_text = f"\n[Study {i}]"
                if paper_title:
                    ev_text += f"\nTitle: {paper_title}"
                if paper_authors:
                    ev_text += f"\nAuthor(s): {paper_authors} et al." if paper_authors else ""
                if paper_year:
                    ev_text += f" ({paper_year})"
                ev_text += f"\nType: {ev.get('study_type', 'Unknown')}"
                if ev.get('sample_size'):
                    ev_text += f" | Sample size: n={ev.get('sample_size')}"
                if ev.get('population'):
                    ev_text += f"\nPopulation: {ev.get('population', '')[:100]}"
                if ev.get('intervention'):
                    ev_text += f"\nIntervention: {ev.get('intervention', '')[:100]}"
                ev_text += f"\nKey finding: {ev.get('key_results', 'N/A')}"
                if ev.get('limitations'):
                    ev_text += f"\nLimitations: {ev.get('limitations', '')[:150]}"
                evidence_summary.append(ev_text)
            
            # Build structured question summary
            pico_summary = ""
            if structured_question:
                pico_summary = f"""
PICO Framework:
- Population: {structured_question.get('population', 'Not specified')}
- Intervention: {structured_question.get('intervention', 'Not specified')}
- Comparator: {structured_question.get('comparator', 'Not specified')}
- Outcome: {structured_question.get('outcome', 'Not specified')}
"""
            
            user_content = f"""Research Question: {user_query}
{pico_summary}
Evidence from {len(evidence_data)} study/studies:
{chr(10).join(evidence_summary)}

Instructions:
- Synthesize this evidence into a well-formatted academic research brief
- Use citation references [1], [2], [3], etc. when referring to specific studies
- Follow the format requirements exactly, including all required sections
- Write in an academic style suitable for researchers
- Include statistical information and study details where available
- Reference studies by their number [1], [2], [3] when making specific claims"""
            
            summary_text = call_gemini(SYNTHESIS_SYSTEM_PROMPT, user_content)
            
            # Post-process to ensure good formatting
            # Add disclaimer at the end if not present
            if "disclaimer" not in summary_text.lower() and "medical advice" not in summary_text.lower():
                summary_text += "\n\n---\n\n*This synthesis is for research purposes only and does not constitute medical advice.*"
            
            # Extract key points (simple heuristic)
            key_points = []
            for line in summary_text.split('\n'):
                if line.strip().startswith(('-', '*', '•')):
                    key_points.append(line.strip()[1:].strip())
            
            result_content = {
                "summary": summary_text,
                "key_points": key_points[:5],  # Top 5 key points
                "num_evidence_items": len(evidence_data),
            }
            
            return AgentMessage.new_result(
                conversation_id=message.conversation_id,
                sender=self.name,
                receiver=message.sender,
                content=result_content,
                correlation_id=message.correlation_id
            )
            
        except Exception as e:
            return AgentMessage.new_error(
                conversation_id=message.conversation_id,
                sender=self.name,
                receiver=message.sender,
                error_message=f"SummarizerAgent error: {str(e)}",
                correlation_id=message.correlation_id
            )

