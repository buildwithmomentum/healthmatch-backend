import json
from typing import Any, Dict


def parse_metadata(metadata: Any) -> Dict[str, Any]:
    """
    Parse metadata that could be a JSON string, dictionary, or None.
    
    Args:
        metadata: The metadata to parse - can be a JSON string, dict, or None
        
    Returns:
        Dict[str, Any]: A dictionary representation of the metadata
    """
    if metadata is None:
        return {}
    
    if isinstance(metadata, str):
        try:
            return json.loads(metadata)
        except (json.JSONDecodeError, TypeError):
            return {}
    
    if isinstance(metadata, dict):
        return metadata
        
    # For any other type, return empty dict
    return {}
