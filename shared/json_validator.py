"""JSON validation against schema with detailed error reporting."""

import json
from typing import List, Optional, Dict, Any, Union
from dataclasses import dataclass

# Import jsonschema conditionally to handle missing dependency gracefully
try:
    import jsonschema
    from jsonschema import ValidationError as JsonSchemaValidationError
    JSONSCHEMA_AVAILABLE = True
except ImportError:
    JSONSCHEMA_AVAILABLE = False
    # Create dummy class for type hinting when jsonschema not available
    class JsonSchemaValidationError(Exception):
        def __init__(self):
            self.message = ""
            self.absolute_path = []
            self.context = []

# Constants
TYPE_ERROR_PATTERN = "is not of type"
REQUIRED_FIELD_PATTERN = "required"

@dataclass
class ValidationResult:
    is_valid: bool
    errors: List[str]
    parsed_json: Optional[Dict[Any, Any]]
    missing_fields: List[str]
    type_errors: List[str]

def validate_json_against_schema(json_str: str, schema: dict) -> ValidationResult:
    """Validate JSON string against schema with detailed error reporting."""
    
    if not JSONSCHEMA_AVAILABLE:
        return ValidationResult(
            is_valid=False,
            errors=["jsonschema library not available"],
            parsed_json=None,
            missing_fields=[],
            type_errors=[]
        )
    
    # First try to parse JSON
    try:
        parsed_json = json.loads(json_str)
    except json.JSONDecodeError as e:
        return ValidationResult(
            is_valid=False,
            errors=[f"Invalid JSON format: {e}"],
            parsed_json=None,
            missing_fields=[],
            type_errors=[]
        )
    
    # Validate against schema
    try:
        jsonschema.validate(parsed_json, schema)
        return ValidationResult(
            is_valid=True,
            errors=[],
            parsed_json=parsed_json,
            missing_fields=[],
            type_errors=[]
        )
    
    except JsonSchemaValidationError as e:
        errors = extract_validation_errors(e)
        missing_fields = extract_missing_fields(e)
        type_errors = extract_type_errors(e)
        
        return ValidationResult(
            is_valid=False,
            errors=errors,
            parsed_json=parsed_json,
            missing_fields=missing_fields,
            type_errors=type_errors
        )

def extract_validation_errors(exception: JsonSchemaValidationError) -> List[str]:
    """Extract human-readable validation errors."""
    errors = []
    
    # Primary error
    if hasattr(exception, 'message') and exception.message:
        path = _get_error_path(getattr(exception, 'absolute_path', None))
        errors.append(f"At '{path}': {exception.message}")
    
    # Context errors
    if hasattr(exception, 'context'):
        for context_error in exception.context:
            path = _get_error_path(getattr(context_error, 'absolute_path', None))
            errors.append(f"At '{path}': {context_error.message}")
    
    return errors

def extract_missing_fields(exception: JsonSchemaValidationError) -> List[str]:
    """Extract missing required fields."""
    missing_fields = []
    
    # Helper function to process error message
    def process_required_error(error_msg: str, error_path: Optional[List[Union[str, int]]]) -> None:
        if REQUIRED_FIELD_PATTERN in error_msg.lower():
            field_name = _extract_field_name(error_msg)
            if field_name:
                path = _get_error_path(error_path)
                full_path = f"{path}.{field_name}" if path != "root" else field_name
                missing_fields.append(full_path)
    
    # Primary error
    if hasattr(exception, 'message'):
        process_required_error(exception.message, getattr(exception, 'absolute_path', None))
    
    # Context errors
    if hasattr(exception, 'context'):
        for context_error in exception.context:
            process_required_error(
                getattr(context_error, 'message', ''),
                getattr(context_error, 'absolute_path', None)
            )
    
    return missing_fields

def extract_type_errors(exception: JsonSchemaValidationError) -> List[str]:
    """Extract type mismatch errors."""
    type_errors = []
    
    # Primary error
    if hasattr(exception, 'message') and TYPE_ERROR_PATTERN in exception.message:
        path = _get_error_path(getattr(exception, 'absolute_path', None))
        type_errors.append(f"At '{path}': {exception.message}")
    
    # Context errors
    if hasattr(exception, 'context'):
        for context_error in exception.context:
            if hasattr(context_error, 'message') and TYPE_ERROR_PATTERN in context_error.message:
                path = _get_error_path(getattr(context_error, 'absolute_path', None))
                type_errors.append(f"At '{path}': {context_error.message}")
    
    return type_errors

def _get_error_path(absolute_path: Optional[List[Union[str, int]]]) -> str:
    """Helper to get formatted error path."""
    return ".".join(str(p) for p in absolute_path) if absolute_path else "root"

def _extract_field_name(message: str) -> Optional[str]:
    """Helper to extract field name from error message."""
    if "'" in message:
        return message.split("'")[1]
    return None

def suggest_fixes(errors: List[str]) -> List[str]:
    """Generate suggestions to fix validation errors."""
    suggestions = []
    
    for error in errors:
        if REQUIRED_FIELD_PATTERN in error.lower():
            suggestions.append("Add missing required fields to the JSON output")
        elif TYPE_ERROR_PATTERN in error.lower():
            suggestions.append("Check data types - ensure strings are quoted, numbers are unquoted")
        elif "invalid json" in error.lower():
            suggestions.append("Fix JSON syntax - check for missing quotes, commas, or brackets")
        else:
            suggestions.append("Review schema requirements and adjust output accordingly")
    
    return list(set(suggestions))  # Remove duplicates

def validate_partial_json(json_str: str, schema: dict, required_fields_only: bool = True) -> ValidationResult:
    """Validate JSON with relaxed requirements (useful for partial extractions)."""
    if required_fields_only:
        # Create a relaxed schema with only required fields
        relaxed_schema = create_relaxed_schema(schema)
        return validate_json_against_schema(json_str, relaxed_schema)
    else:
        return validate_json_against_schema(json_str, schema)

def create_relaxed_schema(schema: dict) -> dict:
    """Create a relaxed version of schema with only required fields."""
    relaxed = schema.copy()
    
    # Remove non-required fields from validation
    if "properties" in relaxed and "required" in relaxed:
        required_props = {}
        for field in relaxed["required"]:
            if field in relaxed["properties"]:
                required_props[field] = relaxed["properties"][field]
        relaxed["properties"] = required_props
    
    return relaxed
