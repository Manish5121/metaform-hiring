"""Simplified LLM client with DSPy integration - Gemini focused with proper adapter configuration."""

import os
import time
import tiktoken
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

try:
    import dspy
    DSPY_AVAILABLE = True
except ImportError:
    DSPY_AVAILABLE = False
    dspy = None

# Import configuration
from config.settings import SUPPORTED_MODELS, LLMConfig, default_config

@dataclass
class LLMResponse:
    content: str
    prompt_tokens: int
    completion_tokens: int
    cost_usd: float
    model: str
    provider: str = "gemini"
    success: bool = True
    error_message: Optional[str] = None
    raw_response: Optional[Dict[str, Any]] = None
    logprobs: Optional[Dict[str, Any]] = None
    
    @property
    def cost(self) -> float:
        """Alias for cost_usd for backward compatibility."""
        return self.cost_usd
    
    @property
    def token_usage(self) -> Dict[str, int]:
        """Token usage in standard format."""
        return {
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.prompt_tokens + self.completion_tokens
        }

class LLMClient:
    """Simplified LLM client focused on Gemini with clean DSPy integration."""
    
    def __init__(self, model: Optional[str] = None, api_key: Optional[str] = None, config: Optional[LLMConfig] = None):
        """Initialize LLM client with specified model and configuration."""
        if not DSPY_AVAILABLE:
            raise ImportError("DSPy is required but not available. Install with: pip install dspy-ai")
        
        # Use provided config or default
        if config:
            self.config = config
        else:
            self.config = default_config.llm
            # Override with provided parameters
            if model:
                self.config.model = model
            if api_key:
                self.config.api_key = api_key
        
        # Validate model
        if self.config.model not in SUPPORTED_MODELS:
            raise ValueError(f"Unsupported model: {self.config.model}. Supported: {list(SUPPORTED_MODELS.keys())}")
        
        self.model = self.config.model
        self.api_key = self.config.api_key or os.getenv("GEMINI_API_KEY")
        
        if not self.api_key:
            raise ValueError("""
GEMINI_API_KEY environment variable or api_key parameter required.

To fix this:
1. Get a Gemini API key from: https://aistudio.google.com/app/apikey
2. Set it as environment variable: export GEMINI_API_KEY=your_key_here
3. Or pass it directly: LLMClient(api_key="your_key_here")
""")
        
        # Configure DSPy with Gemini
        self._configure_dspy()
        
        print(f"✓ DSPy configured with {self.model}")
    
    def _configure_dspy(self):
        """Configure DSPy with current model using direct LM without JSONAdapter to avoid parsing issues."""
        try:
            # Create LM instance using all configuration from settings
            lm = dspy.LM(
                f"{self.config.provider}/{self.model}", 
                api_key=self.api_key, 
                max_tokens=self.config.max_tokens,
                temperature=self.config.temperature,
                top_p=self.config.top_p
            )
            
            # Skip JSONAdapter entirely - use direct LM configuration
            # This avoids the "Expected to find output fields" parsing issue
            dspy.configure(lm=lm)
            print(f"✓ DSPy configured with direct LM (no adapter) for {self.model}")
            
        except Exception as e:
            print(f"❌ DSPy configuration failed: {e}")
            raise ValueError(f"Failed to configure DSPy with {self.model}: {e}")
    
    def get_context_window(self) -> int:
        """Get context window size for current model."""
        return SUPPORTED_MODELS[self.model]["context_window"]
    
    def count_tokens(self, text: str) -> int:
        """Estimate token count (rough approximation for Gemini)."""
        # Gemini doesn't have tiktoken, use rough approximation
        return len(text) // 4
    
    def calculate_cost(self, prompt_tokens: int, completion_tokens: int) -> float:
        """Calculate cost in USD for token usage."""
        model_info = SUPPORTED_MODELS[self.model]
        
        # Convert to cost per token (pricing is per 1K tokens)
        prompt_cost = (prompt_tokens / 1000) * model_info["input_cost"]
        completion_cost = (completion_tokens / 1000) * model_info["output_cost"]
        
        return prompt_cost + completion_cost
