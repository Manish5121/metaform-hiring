"""Simple extraction coordinator for basic JSON extraction tasks."""

import json
import os
from typing import Dict, Any, Optional, List
from dataclasses import dataclass

from shared.schema_parser import analyze_schema_complexity, SchemaComplexity
from shared.llm_client import LLMClient, LLMResponse
from shared.json_validator import validate_json_against_schema, ValidationResult
from shared.confidence_calculator import calculate_confidence, ConfidenceMetrics

@dataclass
class SimpleExtractionResult:
    success: bool
    extracted_json: Optional[Dict[Any, Any]]
    raw_response: str
    confidence: ConfidenceMetrics
    validation_result: ValidationResult
    error_message: Optional[str]
    token_usage: Dict[str, int]
    cost: float

class SimpleCoordinator:
    """Coordinator for simple and moderate extraction tasks (≤5 nesting levels, ≤100 objects)."""
    
    def __init__(self, llm_client: LLMClient):
        self.llm_client = llm_client
        self.max_retries = 2
    
    def extract(
        self,
        text: str,
        schema: dict,
        context: Optional[str] = None
    ) -> SimpleExtractionResult:
        """Extract structured information from text using simple approach."""
        
        # Analyze schema complexity
        complexity_result = analyze_schema_complexity(schema)
        
        # Select appropriate Gemini model - now just uses user's choice
        selected_model = self.llm_client.model
        
        # Update LLM client model if different (simplified for Gemini-only)
        original_model = self.llm_client.model
        
        # No model switching - use what user specified
        # if selected_model != original_model:
        #     self.llm_client.model = selected_model
        #     # Reconfigure DSPy with new model
        #     self.llm_client._configure_dspy()
        
        try:
            # Perform extraction based on complexity
            if complexity_result.complexity in [SchemaComplexity.SIMPLE, SchemaComplexity.MODERATE]:
                result = self._extract_with_dspy(text, schema, context)
            else:
                return SimpleExtractionResult(
                    success=False,
                    extracted_json=None,
                    raw_response="",
                    confidence=ConfidenceMetrics(0.0, 0.0, 0.0, 0.0, None, {}),
                    validation_result=ValidationResult(False, ["Schema too complex for simple coordinator"], None, [], []),
                    error_message=f"Schema complexity is {complexity_result.complexity.value}, expected SIMPLE or MODERATE",
                    token_usage={"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
                    cost=0.0
                )
        finally:
            # No model switching, so no restore needed
            pass
        
        return result
    
    def _estimate_total_context_size(self, text: str, schema: dict, examples: list = None) -> int:
        """Estimate total token usage including text, schema, examples, and system prompt"""
        
        # Base system prompt (~200 tokens)
        base_tokens = 200
        
        # Text tokens (approximate 1 token per 4 characters)
        text_tokens = len(text) // 4
        
        # Schema tokens (JSON structure is typically more token-dense)
        schema_str = json.dumps(schema, indent=2)
        schema_tokens = len(schema_str) // 3  # JSON is more dense
        
        # Examples tokens if provided
        examples_tokens = 0
        if examples:
            for example in examples:
                example_str = json.dumps(example, indent=2) if isinstance(example, dict) else str(example)
                examples_tokens += len(example_str) // 3
        
        # Add buffer for response generation (estimated at 20% of input)
        total_input_tokens = base_tokens + text_tokens + schema_tokens + examples_tokens
        response_buffer = int(total_input_tokens * 0.2)
        
        total_estimated = total_input_tokens + response_buffer
        
        return total_estimated

    def _perform_dspy_extraction(
        self,
        text: str,
        schema: dict,
        context: Optional[str] = None
    ) -> LLMResponse:
        """Perform the actual DSPy extraction."""
        from shared.prompt_builder import extract_with_dspy
        
        try:
            # Use DSPy for extraction with built-in retry logic
            result_content = extract_with_dspy(
                text=text,
                schema=schema,
                context=context,
                max_retries=self.max_retries
            )
            
            # Clean the response - remove markdown code blocks
            cleaned_content = self._clean_json_response(result_content)
            
            # Count tokens for cost calculation
            prompt_tokens = self.llm_client.count_tokens(f"{text} {json.dumps(schema)}")
            completion_tokens = self.llm_client.count_tokens(result_content)
            cost = self.llm_client.calculate_cost(prompt_tokens, completion_tokens)
            
            return LLMResponse(
                content=cleaned_content,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                cost_usd=cost,
                model=self.llm_client.model,
                provider="gemini",
                success=True,
                error_message=None,
                logprobs=None,
                raw_response=result_content
            )
            
        except Exception as e:
            return LLMResponse(
                content="",
                prompt_tokens=0,
                completion_tokens=0,
                cost_usd=0.0,
                model=self.llm_client.model,
                provider="gemini",
                success=False,
                error_message=str(e),
                logprobs=None,
                raw_response=None
            )
    
    def _clean_json_response(self, response: str) -> str:
        """Clean DSPy response to extract pure JSON - now handled in prompt_builder."""
        # Import the enhanced cleaning function from prompt_builder
        from shared.prompt_builder import _clean_json_response
        return _clean_json_response(response)
    
    def _extract_with_dspy(
        self,
        text: str,
        schema: dict,
        context: Optional[str] = None
    ) -> SimpleExtractionResult:
        """Extract using DSPy with retry logic."""
        
        # Attempt extraction with retries
        for attempt in range(self.max_retries + 1):
            try:
                result = self._try_single_extraction(text, schema, context)
                if result.success or attempt == self.max_retries:
                    return result
                    
            except Exception as e:
                if attempt == self.max_retries:
                    return self._create_failure_result(f"Extraction failed: {str(e)}")
        
        # Should not reach here, but fallback
        return self._create_failure_result("Unknown error occurred")
    
    def _try_single_extraction(
        self,
        text: str,
        schema: dict,
        context: Optional[str] = None
    ) -> SimpleExtractionResult:
        """Try a single extraction attempt."""
        
        # Use DSPy for extraction
        llm_response = self._perform_dspy_extraction(text, schema, context)
        
        if not llm_response.success:
            return self._create_failure_result("LLM generation failed", llm_response)
        
        # Validate JSON
        validation_result = validate_json_against_schema(llm_response.content, schema)
        
        # Calculate confidence
        confidence = calculate_confidence(
            extracted_json=llm_response.content,
            schema=schema,
            llm_response=llm_response.raw_response,
            original_text=text
        )
        
        # Return result based on validation
        if validation_result.is_valid:
            return SimpleExtractionResult(
                success=True,
                extracted_json=validation_result.parsed_json,
                raw_response=llm_response.content,
                confidence=confidence,
                validation_result=validation_result,
                error_message=None,
                token_usage=llm_response.token_usage,
                cost=llm_response.cost
            )
        else:
            return SimpleExtractionResult(
                success=False,
                extracted_json=validation_result.parsed_json,
                raw_response=llm_response.content,
                confidence=confidence,
                validation_result=validation_result,
                error_message=f"Validation failed: {validation_result.errors}",
                token_usage=llm_response.token_usage,
                cost=llm_response.cost
            )
    
    def _create_failure_result(self, error_message: str, llm_response=None):
        """Create a failure result with consistent structure."""
        return SimpleExtractionResult(
            success=False,
            extracted_json=None,
            raw_response=llm_response.content if llm_response else "",
            confidence=ConfidenceMetrics(0.0, 0.0, 0.0, 0.0, None, {}),
            validation_result=ValidationResult(False, [error_message], None, [], []),
            error_message=error_message,
            token_usage=llm_response.token_usage if llm_response else {"prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0},
            cost=llm_response.cost if llm_response else 0.0
        )
    
    def _build_retry_prompt(
        self,
        original_prompt,
        failed_output: str,
        validation_errors: List[str]
    ):
        """Build retry prompt with error feedback."""
        error_feedback = "\n".join(f"- {error}" for error in validation_errors)
        
        retry_message = f"""The previous attempt had validation errors:
{error_feedback}

Previous output:
{failed_output}

Please fix these issues and provide a corrected JSON response that matches the schema exactly."""
        
        # Create new prompt with error feedback
        return type(original_prompt)(
            system_message=original_prompt.system_message + "\n\nIMPORTANT: Pay careful attention to the schema requirements and ensure the JSON is valid.",
            user_message=original_prompt.user_message + "\n\n" + retry_message,
            examples=original_prompt.examples,
            schema_hint=original_prompt.schema_hint
        )
    
    def extract_batch(
        self,
        texts: List[str],
        schema: dict,
        context: Optional[str] = None
    ) -> List[SimpleExtractionResult]:
        """Extract from multiple texts using the same schema."""
        results = []
        
        for text in texts:
            result = self.extract(
                text=text,
                schema=schema,
                context=context
            )
            results.append(result)
        
        return results
    
    def get_performance_stats(self, results: List[SimpleExtractionResult]) -> Dict[str, Any]:
        """Calculate performance statistics for a batch of results."""
        if not results:
            return {}
        
        successful_results = [r for r in results if r.success]
        total_cost = sum(r.cost for r in results)
        total_tokens = sum(r.token_usage.get("total_tokens", 0) for r in results)
        avg_confidence = sum(r.confidence.overall_confidence for r in successful_results) / len(successful_results) if successful_results else 0.0
        
        return {
            "total_extractions": len(results),
            "successful_extractions": len(successful_results),
            "success_rate": len(successful_results) / len(results),
            "total_cost": total_cost,
            "total_tokens": total_tokens,
            "average_confidence": avg_confidence,
            "average_cost_per_extraction": total_cost / len(results),
            "average_tokens_per_extraction": total_tokens / len(results)
        }
