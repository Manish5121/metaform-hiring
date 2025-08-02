"""Confidence calculation for extracted JSON based on multiple factors."""

import json
import re
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

@dataclass
class ConfidenceMetrics:
    overall_confidence: float
    completion_score: float
    format_score: float
    consistency_score: float
    logprob_score: Optional[float]
    factors: Dict[str, float]

def calculate_confidence(
    extracted_json: str,
    schema: dict,
    llm_response: Optional[Dict[str, Any]] = None,
    original_text: str = "",
    expected_fields: Optional[List[str]] = None
) -> ConfidenceMetrics:
    """Calculate overall confidence score for extracted JSON."""
    
    # Initialize scores
    completion_score = calculate_completion_score(extracted_json, schema, expected_fields)
    format_score = calculate_format_score(extracted_json)
    consistency_score = calculate_consistency_score(extracted_json, original_text)
    logprob_score = extract_logprob_score(llm_response) if llm_response else None
    
    # Calculate factors
    factors = {
        "completion": completion_score,
        "format": format_score,
        "consistency": consistency_score,
    }
    
    if logprob_score is not None:
        factors["logprob"] = logprob_score
    
    # Calculate weighted overall confidence
    weights = {
        "completion": 0.4,  # Most important - did we extract the required fields
        "format": 0.3,      # JSON validity and structure
        "consistency": 0.2, # Consistency with source text
        "logprob": 0.1      # LLM confidence (if available)
    }
    
    overall_confidence = 0.0
    total_weight = 0.0
    
    for factor, score in factors.items():
        if factor in weights:
            overall_confidence += weights[factor] * score
            total_weight += weights[factor]
    
    # Normalize by actual weights used
    if total_weight > 0:
        overall_confidence /= total_weight
    
    return ConfidenceMetrics(
        overall_confidence=overall_confidence,
        completion_score=completion_score,
        format_score=format_score,
        consistency_score=consistency_score,
        logprob_score=logprob_score,
        factors=factors
    )

def calculate_completion_score(
    extracted_json: str,
    schema: dict,
    expected_fields: Optional[List[str]] = None
) -> float:
    """Calculate how complete the extraction is based on schema requirements."""
    
    try:
        parsed_json = json.loads(extracted_json)
    except json.JSONDecodeError:
        return 0.0
    
    # Get required fields from schema
    required_fields = schema.get("required", [])
    if expected_fields:
        required_fields.extend(expected_fields)
    
    if not required_fields:
        # If no required fields, check if we have any data
        return 1.0 if parsed_json else 0.0
    
    # Count how many required fields are present and non-empty
    present_fields = 0
    for field in required_fields:
        if field in parsed_json:
            value = parsed_json[field]
            # Consider field present if it's not None and not empty string
            if value is not None and value != "":
                present_fields += 1
    
    return present_fields / len(required_fields)

def calculate_format_score(extracted_json: str) -> float:
    """Calculate format quality score based on JSON validity and structure."""
    
    # Base score for valid JSON
    try:
        parsed_json = json.loads(extracted_json)
        base_score = 0.7  # Valid JSON gets 70% base score
    except json.JSONDecodeError:
        return 0.0
    
    # Additional points for good structure
    structure_bonus = 0.0
    
    # Bonus for having nested structure (indicates complexity)
    if isinstance(parsed_json, dict):
        if any(isinstance(v, (dict, list)) for v in parsed_json.values()):
            structure_bonus += 0.1
    
    # Bonus for having multiple fields
    if isinstance(parsed_json, dict) and len(parsed_json) > 1:
        structure_bonus += 0.1
    
    # Bonus for having reasonable data types (not all strings)
    if isinstance(parsed_json, dict):
        value_types = [type(v).__name__ for v in parsed_json.values()]
        unique_types = set(value_types)
        if len(unique_types) > 1:
            structure_bonus += 0.1
    
    return min(1.0, base_score + structure_bonus)

def calculate_consistency_score(extracted_json: str, original_text: str) -> float:
    """Calculate consistency between extracted JSON and original text."""
    
    if not original_text:
        return 0.5  # Neutral score if no original text
    
    try:
        parsed_json = json.loads(extracted_json)
    except json.JSONDecodeError:
        return 0.0
    
    # Extract all text values from JSON
    json_values = extract_text_values(parsed_json)
    if not json_values:
        return 0.5  # Neutral if no text values to compare
    
    # Normalize texts for comparison
    original_normalized = normalize_text(original_text)
    
    # Check how many JSON values appear in or are consistent with original text
    consistent_values = 0
    total_values = len(json_values)
    
    for value in json_values:
        if is_consistent_with_source(value, original_normalized):
            consistent_values += 1
    
    return consistent_values / total_values if total_values > 0 else 0.5

def extract_text_values(obj: Any) -> List[str]:
    """Recursively extract all string values from JSON object."""
    values = []
    
    if isinstance(obj, str):
        # Only include meaningful strings (not empty, not just numbers)
        if len(obj.strip()) > 0 and not obj.strip().isdigit():
            values.append(obj.strip())
    elif isinstance(obj, dict):
        for v in obj.values():
            values.extend(extract_text_values(v))
    elif isinstance(obj, list):
        for item in obj:
            values.extend(extract_text_values(item))
    
    return values

def normalize_text(text: str) -> str:
    """Normalize text for comparison."""
    # Convert to lowercase and remove extra whitespace
    normalized = re.sub(r'\s+', ' ', text.lower().strip())
    # Remove punctuation for looser matching
    normalized = re.sub(r'[^\w\s]', ' ', normalized)
    return normalized

def is_consistent_with_source(extracted_value: str, source_text: str) -> bool:
    """Check if extracted value is consistent with source text."""
    if not extracted_value or not source_text:
        return False
    
    # Normalize both texts
    extracted_norm = normalize_text(extracted_value)
    
    # Direct substring match
    if extracted_norm in source_text:
        return True
    
    # Word-level match (all words in extracted value appear in source)
    extracted_words = extracted_norm.split()
    if len(extracted_words) > 0:
        source_words = set(source_text.split())
        matched_words = sum(1 for word in extracted_words if word in source_words)
        # Consider consistent if majority of words match
        return matched_words / len(extracted_words) > 0.7
    
    return False

def extract_logprob_score(llm_response: Dict[str, Any]) -> Optional[float]:
    """Extract confidence score from LLM response logprobs."""
    
    # Try to extract logprobs from different response formats
    logprobs = None
    
    # OpenAI format
    if "choices" in llm_response:
        choice = llm_response["choices"][0]
        if "logprobs" in choice and choice["logprobs"]:
            if "content" in choice["logprobs"]:
                # Get average logprob for the response
                content_logprobs = choice["logprobs"]["content"]
                if content_logprobs:
                    total_logprob = sum(token.get("logprob", 0) for token in content_logprobs)
                    logprobs = total_logprob / len(content_logprobs)
    
    # Convert logprob to confidence score (0-1)
    if logprobs is not None:
        # Logprobs are negative, closer to 0 is higher confidence
        # Map typical range (-10 to 0) to (0 to 1)
        confidence = max(0.0, min(1.0, (logprobs + 10) / 10))
        return confidence
    
    return None

def get_confidence_label(confidence: float) -> str:
    """Get human-readable confidence label."""
    if confidence >= 0.9:
        return "Very High"
    elif confidence >= 0.7:
        return "High"
    elif confidence >= 0.5:
        return "Medium"
    elif confidence >= 0.3:
        return "Low"
    else:
        return "Very Low"

def suggest_improvements(metrics: ConfidenceMetrics) -> List[str]:
    """Suggest improvements based on confidence metrics."""
    suggestions = []
    
    if metrics.completion_score < 0.8:
        suggestions.append("Try extracting more required fields from the source text")
    
    if metrics.format_score < 0.8:
        suggestions.append("Improve JSON structure and data type accuracy")
    
    if metrics.consistency_score < 0.6:
        suggestions.append("Ensure extracted values match the source text more closely")
    
    if metrics.logprob_score and metrics.logprob_score < 0.6:
        suggestions.append("Consider using more specific prompts or examples")
    
    if metrics.overall_confidence < 0.5:
        suggestions.append("Consider using a simpler extraction approach or breaking down the task")
    
    return suggestions
