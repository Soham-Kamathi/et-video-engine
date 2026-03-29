import re
import json
from typing import Dict, Any

def enrich_with_citations(text: str, source_registry: Dict[str, Any]) -> tuple[str, list]:
    """
    Takes a chunk of text or full text, finds [src_N] tags, and extracts the matched citations.
    Returns (modified_text_if_needed, list_of_matched_sources).
    """
    pattern = r'\[src_(\d+)\]'
    matches = re.finditer(pattern, text)
    
    extracted_sources = []
    
    for match in matches:
        src_id = f"src_{match.group(1)}"
        if src_id in source_registry:
            extracted_sources.append(source_registry[src_id])
            
    # For now, we can leave [src_N] in the text so frontend can replace it with a clickable pill, 
    # and we just return the metadata so frontend can build the right sidebar.
    return text, extracted_sources
