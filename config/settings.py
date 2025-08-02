"""Application settings and configuration."""

import os
from typing import Optional, Dict, Any
from dataclasses import dataclass

# Supported model configurations
SUPPORTED_MODELS = {
    "gemini-1.5-pro": {
        "context_window": 1_000_000, 
        "input_cost": 0.00125, 
        "output_cost": 0.005
    },
    "gemini-2.5-pro": {
        "context_window": 1_000_000, 
        "input_cost": 0.00125, 
        "output_cost": 0.005
    },
    "gemini-1.5-flash": {
        "context_window": 1_000_000, 
        "input_cost": 0.000075, 
        "output_cost": 0.0003
    },
    "gemini-2.5-flash": {
        "context_window": 1_000_000, 
        "input_cost": 0.000075, 
        "output_cost": 0.0003
    },
}

@dataclass
class LLMConfig:
    """Configuration for Gemini LLM provider."""
    provider: str = "gemini"
    model: str = "gemini-2.5-pro"
    api_key: Optional[str] = None
    temperature: float = 0.1
    max_tokens: Optional[int] = None  # None allows unlimited output for complex extractions
    top_p: float = 0.9
    timeout: int = 60
    max_retries: int = 3
    
    def __post_init__(self):
        if not self.api_key:
            self.api_key = os.getenv("GEMINI_API_KEY")

@dataclass
class ExtractionConfig:
    """Configuration for extraction behavior."""
    max_retries: int = 2
    confidence_threshold: float = 0.7
    enable_validation: bool = True
    enable_confidence_calculation: bool = True
    batch_size: int = 10
    
@dataclass
class AppConfig:
    """Main application configuration."""
    llm: LLMConfig
    extraction: ExtractionConfig
    debug: bool = False
    log_level: str = "INFO"
    
    @classmethod
    def from_env(cls) -> "AppConfig":
        """Create configuration from environment variables."""
        return cls(
            llm=LLMConfig(
                provider=os.getenv("LLM_PROVIDER", "gemini"),
                model=os.getenv("LLM_MODEL", "gemini-2.5-pro"),
                api_key=None,  # Will be set in LLMConfig.__post_init__
                temperature=float(os.getenv("LLM_TEMPERATURE", "0.1")),
                max_tokens=int(os.getenv("LLM_MAX_TOKENS")) if os.getenv("LLM_MAX_TOKENS") else None,
                top_p=float(os.getenv("LLM_TOP_P", "0.9")),
                timeout=int(os.getenv("LLM_TIMEOUT", "60")),
                max_retries=int(os.getenv("LLM_MAX_RETRIES", "3"))
            ),
            extraction=ExtractionConfig(
                max_retries=int(os.getenv("EXTRACTION_MAX_RETRIES", "2")),
                confidence_threshold=float(os.getenv("CONFIDENCE_THRESHOLD", "0.7")),
                enable_validation=os.getenv("ENABLE_VALIDATION", "true").lower() == "true",
                enable_confidence_calculation=os.getenv("ENABLE_CONFIDENCE", "true").lower() == "true",
                batch_size=int(os.getenv("BATCH_SIZE", "10"))
            ),
            debug=os.getenv("DEBUG", "false").lower() == "true",
            log_level=os.getenv("LOG_LEVEL", "INFO").upper()
        )

default_config = AppConfig.from_env()

CONFIDENCE_THRESHOLD = default_config.extraction.confidence_threshold
