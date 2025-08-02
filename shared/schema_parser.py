"""Schema analysis and complexity classification."""

from enum import Enum
from typing import List, Dict, Any
from dataclasses import dataclass

class SchemaComplexity(Enum):
    SIMPLE = "simple"
    MODERATE = "moderate"
    COMPLEX = "complex"

class SchemaMetrics:
    def __init__(self, nesting_depth: int, object_count: int, literal_count: int, 
                 enum_count: int, required_fields: List[str], complexity: SchemaComplexity,
                 conditional_patterns: int = 0):
        self.nesting_depth = nesting_depth
        self.object_count = object_count
        self.literal_count = literal_count
        self.enum_count = enum_count
        self.required_fields = required_fields
        self.complexity = complexity
        self.conditional_patterns = conditional_patterns

def count_nesting_depth(schema_dict: dict, current_depth: int = 0) -> int:
    """Recursively count maximum nesting depth in schema."""
    if not isinstance(schema_dict, dict):
        return current_depth
    
    max_depth = current_depth
    
    if "properties" in schema_dict:
        for prop_schema in schema_dict["properties"].values():
            depth = count_nesting_depth(prop_schema, current_depth + 1)
            max_depth = max(max_depth, depth)
    
    if "items" in schema_dict:
        depth = count_nesting_depth(schema_dict["items"], current_depth + 1)
        max_depth = max(max_depth, depth)
    
    for key in ["oneOf", "anyOf", "allOf"]:
        if key in schema_dict:
            for sub_schema in schema_dict[key]:
                depth = count_nesting_depth(sub_schema, current_depth + 1)
                max_depth = max(max_depth, depth)
    
    return max_depth

def count_objects(schema_dict: dict) -> int:
    """Count total number of object definitions in schema."""
    if not isinstance(schema_dict, dict):
        return 0
    
    count = 0
    
    if "properties" in schema_dict:
        count += 1
        for prop_schema in schema_dict["properties"].values():
            count += count_objects(prop_schema)
    
    if "items" in schema_dict:
        count += count_objects(schema_dict["items"])
    
    for key in ["oneOf", "anyOf", "allOf"]:
        if key in schema_dict:
            for sub_schema in schema_dict[key]:
                count += count_objects(sub_schema)
    
    return count

def count_literals(schema_dict: dict) -> int:
    """Count total number of literal/primitive fields in schema."""
    if not isinstance(schema_dict, dict):
        return 0
    
    count = 0
    
    if "properties" in schema_dict:
        for prop_schema in schema_dict["properties"].values():
            if isinstance(prop_schema, dict):
                prop_type = prop_schema.get("type", "")
                if prop_type in ["string", "number", "integer", "boolean"]:
                    count += 1
                else:
                    count += count_literals(prop_schema)
    
    if "items" in schema_dict:
        count += count_literals(schema_dict["items"])
    
    for key in ["oneOf", "anyOf", "allOf"]:
        if key in schema_dict:
            for sub_schema in schema_dict[key]:
                count += count_literals(sub_schema)
    
    return count

def count_enums(schema_dict: dict) -> int:
    """Count total number of enum fields in schema."""
    if not isinstance(schema_dict, dict):
        return 0
    
    count = 0
    
    if "enum" in schema_dict:
        count += 1
    
    if "properties" in schema_dict:
        for prop_schema in schema_dict["properties"].values():
            count += count_enums(prop_schema)
    
    if "items" in schema_dict:
        count += count_enums(schema_dict["items"])
    
    for key in ["oneOf", "anyOf", "allOf"]:
        if key in schema_dict:
            for sub_schema in schema_dict[key]:
                count += count_enums(sub_schema)
    
    return count

def count_conditional_patterns(schema_dict: dict) -> int:
    """Count oneOf/anyOf/allOf patterns that indicate complex validation logic."""
    if not isinstance(schema_dict, dict):
        return 0
    
    count = 0
    
    for key in ["oneOf", "anyOf", "allOf"]:
        if key in schema_dict:
            count += 1
    
    if "properties" in schema_dict:
        for prop_schema in schema_dict["properties"].values():
            count += count_conditional_patterns(prop_schema)
    
    if "items" in schema_dict:
        count += count_conditional_patterns(schema_dict["items"])
    
    for key in ["oneOf", "anyOf", "allOf"]:
        if key in schema_dict:
            for sub_schema in schema_dict[key]:
                count += count_conditional_patterns(sub_schema)
    
    return count

def extract_required_fields(schema_dict: dict, prefix: str = "") -> List[str]:
    """Extract all required field paths from schema."""
    if not isinstance(schema_dict, dict):
        return []
    
    required_fields = []
    
    if "required" in schema_dict and "properties" in schema_dict:
        for field in schema_dict["required"]:
            field_path = f"{prefix}.{field}" if prefix else field
            required_fields.append(field_path)
    
    if "properties" in schema_dict:
        for prop_name, prop_schema in schema_dict["properties"].items():
            prop_path = f"{prefix}.{prop_name}" if prefix else prop_name
            required_fields.extend(extract_required_fields(prop_schema, prop_path))
    
    return required_fields

def parse_schema(schema_dict: dict) -> SchemaMetrics:
    """Analyze schema and return comprehensive metrics."""
    nesting_depth = count_nesting_depth(schema_dict)
    object_count = count_objects(schema_dict)
    literal_count = count_literals(schema_dict)
    enum_count = count_enums(schema_dict)
    conditional_patterns = count_conditional_patterns(schema_dict)
    required_fields = extract_required_fields(schema_dict)
    
    complexity = classify_complexity_from_metrics(
        nesting_depth, object_count, literal_count
    )
    
    return SchemaMetrics(
        nesting_depth=nesting_depth,
        object_count=object_count,
        literal_count=literal_count,
        enum_count=enum_count,
        required_fields=required_fields,
        complexity=complexity,
        conditional_patterns=conditional_patterns
    )

def classify_complexity_from_metrics(nesting_depth: int, object_count: int, literal_count: int) -> SchemaComplexity:
    """Classify complexity based on metrics."""
    if nesting_depth <= 3 and object_count <= 50 and literal_count <= 1000:
        return SchemaComplexity.SIMPLE
    elif nesting_depth > 5 or object_count > 100 or literal_count > 5000:
        return SchemaComplexity.COMPLEX
    else:
        return SchemaComplexity.MODERATE

def classify_complexity(metrics: SchemaMetrics) -> SchemaComplexity:
    """Classify schema complexity from metrics object."""
    return metrics.complexity

def extract_field_descriptions(schema_dict: dict, prefix: str = "") -> Dict[str, str]:
    """Extract field descriptions from schema."""
    descriptions = {}
    
    if not isinstance(schema_dict, dict):
        return descriptions
    
    if "description" in schema_dict:
        field_path = prefix if prefix else "root"
        descriptions[field_path] = schema_dict["description"]
    
    if "properties" in schema_dict:
        for prop_name, prop_schema in schema_dict["properties"].items():
            prop_path = f"{prefix}.{prop_name}" if prefix else prop_name
            if isinstance(prop_schema, dict) and "description" in prop_schema:
                descriptions[prop_path] = prop_schema["description"]
            
            nested_descriptions = extract_field_descriptions(prop_schema, prop_path)
            descriptions.update(nested_descriptions)
    
    return descriptions

@dataclass
class ComplexityAnalysisResult:
    """Result of schema complexity analysis."""
    complexity: SchemaComplexity
    metrics: SchemaMetrics
    reasoning: str

def analyze_schema_complexity(schema_dict: dict) -> ComplexityAnalysisResult:
    """Comprehensive schema complexity analysis with detailed reasoning."""
    
    metrics = parse_schema(schema_dict)
    complexity = classify_complexity(metrics)
    
    reasoning_parts = []
    reasoning_parts.append(f"Max nesting depth: {metrics.nesting_depth}")
    reasoning_parts.append(f"Object count: {metrics.object_count}")
    reasoning_parts.append(f"Literal count: {metrics.literal_count}")
    reasoning_parts.append(f"Required fields: {len(metrics.required_fields)}")
    reasoning_parts.append(f"Enum count: {metrics.enum_count}")
    reasoning_parts.append(f"Conditional patterns (oneOf/anyOf/allOf): {metrics.conditional_patterns}")
    
    if complexity == SchemaComplexity.SIMPLE:
        reasoning_parts.append("Classified as SIMPLE: ≤3 nesting levels and ≤50 total objects")
    elif complexity == SchemaComplexity.MODERATE:
        reasoning_parts.append("Classified as MODERATE: 4-5 nesting levels or 51-100 total objects")
    else:
        reasoning_parts.append("Classified as COMPLEX: >5 nesting levels or >100 total objects")
    
    reasoning = "; ".join(reasoning_parts)
    
    return ComplexityAnalysisResult(
        complexity=complexity,
        metrics=metrics,
        reasoning=reasoning
    )
