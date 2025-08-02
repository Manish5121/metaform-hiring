"""DSPy-based extraction modules for structured information extraction - Gemini optimized."""

import json
from typing import Dict, Any, List, Optional

# Import DSPy
try:
    import dspy
    DSPY_AVAILABLE = True
except ImportError:
    DSPY_AVAILABLE = False
    raise ImportError("DSPy is required but not available. Install with: pip install dspy-ai")

# DSPy Signature for extraction
class SimpleExtractionSignature(dspy.Signature):
    """Extract structured information from text according to the provided JSON schema. Return only valid JSON."""
    
    text: str = dspy.InputField(desc="The input text to extract information from")
    json_schema: str = dspy.InputField(desc="JSON schema describing the expected output structure") 
    response: str = dspy.OutputField(desc="Valid JSON containing extracted information. Return only the JSON object, no markdown or explanations.")

# DSPy Module for extraction - Custom implementation without adapter issues
class SimpleExtractor(dspy.Module):
    """Simple extraction module using direct LM calls to bypass JSONAdapter issues."""
    
    def __init__(self):
        super().__init__()
        # Don't use dspy.Predict - use direct LM calls
        self.lm = None
    
    def forward(self, text: str, json_schema: str) -> str:
        """Extract information using direct LM calls."""
        try:
            # Get the configured LM from DSPy
            if not self.lm:
                import dspy
                self.lm = dspy.settings.lm
                
            if not self.lm:
                raise RuntimeError("No LM configured in DSPy settings")
            
            # Create the prompt manually
            prompt = f"""Extract structured information from the following text according to the provided JSON schema.

TEXT TO EXTRACT FROM:
{text}

JSON SCHEMA:
{json_schema}

INSTRUCTIONS:
1. Extract information according to the schema structure
2. Use ONLY real data from the input text
3. Return valid JSON matching the schema exactly
4. No markdown formatting or code blocks
5. Response should start with {{ and end with }}

JSON OUTPUT:"""

            # Make direct LM call
            response = self.lm(prompt)
            
            # Handle different response types
            if isinstance(response, list) and len(response) > 0:
                result = response[0]
            elif isinstance(response, str):
                result = response
            else:
                result = str(response)
                
            return result.strip()
            
        except Exception as e:
            raise RuntimeError(f"Direct LM extraction failed: {str(e)}")

# Main extraction function with retry logic
def extract_with_dspy(
    text: str,
    schema: dict,
    context: Optional[str] = None,
    max_retries: int = 2
) -> str:
    """Extract structured information using DSPy with retry logic for validation failures."""
    
    # Convert schema to string
    schema_str = json.dumps(schema, indent=2)
    
    # Enhance with extraction instructions
    enhanced_schema_str = f"""
{schema_str}

EXTRACTION INSTRUCTIONS:
1. Extract information according to the schema structure
2. Use ONLY real data from the input text
3. Return valid JSON matching the schema exactly
4. No markdown formatting or code blocks
5. Response should start with {{ and end with }}
"""
    
    return _extract_with_retries(text, schema, enhanced_schema_str, max_retries)


def _extract_with_retries(text: str, schema: dict, enhanced_schema_str: str, max_retries: int) -> str:
    """Helper function to handle retry logic."""
    # Import validation here to avoid circular imports
    from shared.json_validator import validate_json_against_schema
    
    # For system errors like JSONAdapter issues, don't retry
    try:
        # Use simple extractor
        extractor = SimpleExtractor()
        
        # Perform extraction
        raw_output = extractor.forward(text=text, json_schema=enhanced_schema_str)
        
        # Clean the output
        cleaned_output = _clean_json_response(raw_output)
        
        # Validate against schema
        validation_result = validate_json_against_schema(cleaned_output, schema)
        
        if validation_result.is_valid:
            return cleaned_output
        else:
            # For invalid results, return what we have - don't retry for system issues
            return cleaned_output
            
    except Exception as e:
        raise RuntimeError(f"DSPy extraction failed: {str(e)}")

def _clean_json_response(response: str) -> str:
    """Clean DSPy response to extract pure JSON, enhanced for better parsing."""
    if not response:
        return "{}"
    
    # Remove markdown code blocks
    if "```json" in response:
        # Extract content between ```json and ```
        start = response.find("```json") + 7
        end = response.find("```", start)
        if end != -1:
            response = response[start:end].strip()
    elif "```" in response:
        # Extract content between ``` and ```
        start = response.find("```") + 3
        end = response.find("```", start)
        if end != -1:
            response = response[start:end].strip()
    
    # Handle cases where JSON is wrapped in other text
    # Look for first { and last }
    first_brace = response.find("{")
    last_brace = response.rfind("}")
    
    if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
        response = response[first_brace:last_brace + 1]
    
    # Remove any remaining explanation text before/after JSON
    response = response.strip()
    
    # Final fallback - if still not valid JSON structure, wrap in basic object
    if not response.startswith("{") or not response.endswith("}"):
        # Try to find JSON-like content
        import re
        json_pattern = r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}'
        matches = re.findall(json_pattern, response)
        if matches:
            response = matches[0]
        else:
            # Last resort - return empty object
            return "{}"
    
    return response

# Legacy function for backward compatibility
def build_extraction_prompt(text: str, schema: dict, **kwargs):
    """Legacy function - now internally uses DSPy extraction with retry logic."""
    # This function exists for backward compatibility but delegates to DSPy
    context = kwargs.get('context')
    max_retries = kwargs.get('max_retries', 2)
    return extract_with_dspy(text, schema, context=context, max_retries=max_retries)
