"""
Protected Health Information (PHI) detection utilities.
"""
import re
from typing import List, Tuple, Optional


# Common patterns for PHI detection
PHI_PATTERNS = {
    "ssn": r"\b\d{3}-?\d{2}-?\d{4}\b",  # Social Security Number
    "phone": r"\b\d{3}-?\d{3}-?\d{4}\b",  # Phone number
    "email": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",  # Email (limited detection)
    "date_of_birth": r"\b(0[1-9]|1[0-2])[/-](0[1-9]|[12][0-9]|3[01])[/-]\d{4}\b",  # MM/DD/YYYY
    "mrn": r"\bMRN[:\s]?\d+\b",  # Medical Record Number
    "account_number": r"\bAccount[:\s]?\d+\b",
    # Note: Names and addresses are harder to detect without false positives
    # These patterns are basic and may have false positives
}


def detect_phi_potential(text: str) -> List[Tuple[str, str]]:
    """
    Detect potential PHI patterns in text.
    
    Args:
        text: Text to check for PHI
        
    Returns:
        List of tuples (pattern_name, matched_text) for detected potential PHI
    """
    detections = []
    text_lower = text.lower()
    
    # Check each PHI pattern
    for pattern_name, pattern in PHI_PATTERNS.items():
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            detections.append((pattern_name, match.group()))
    
    return detections


def contains_phi(text: str) -> bool:
    """
    Check if text contains potential PHI.
    
    Args:
        text: Text to check
        
    Returns:
        True if potential PHI detected, False otherwise
    """
    return len(detect_phi_potential(text)) > 0


def validate_query_for_phi(query: str) -> Tuple[bool, Optional[str]]:
    """
    Validate a query string for PHI and return result.
    
    Args:
        query: Query string to validate
        
    Returns:
        Tuple of (is_valid, error_message)
        - is_valid: True if query is safe (no PHI detected)
        - error_message: Error message if PHI detected, None otherwise
    """
    phi_detections = detect_phi_potential(query)
    
    if phi_detections:
        detected_types = [phi_type for phi_type, _ in phi_detections]
        error_msg = (
            "This agent is for literature & research workflows ONLY. "
            "Do not paste patient-identifiable information (PHI). "
            f"Detected potential PHI: {', '.join(set(detected_types))}. "
            "Please rephrase your query to focus on research questions only."
        )
        return False, error_msg
    
    return True, None

