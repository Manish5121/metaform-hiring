# AI Text-to-JSON Extraction System

A comprehensive, three-tier AI system for extracting structured JSON data from unstructured text using advanced LLM coordination and DSPy-based prompt engineering.

## 🚀 Features

- **Three-Tier Architecture**: Automatically routes extraction tasks based on schema complexity

  - **Simple**: ≤3 nesting levels, ≤50 objects (Fast, cost-effective)
  - **Moderate**: 4-5 nesting levels, 51-100 objects (Balanced performance)
  - **Complex**: >5 nesting levels, >100 objects (Advanced reasoning)

- **Intelligent Components**:

  - Schema complexity analysis and automatic routing
  - DSPy-based prompt optimization
  - Comprehensive JSON validation with detailed error reporting
  - Multi-factor confidence scoring (completion, format, consistency, logprobs)
  - Cost tracking and token usage monitoring
  - Retry logic with validation feedback

- **Enhanced CLI**: File input support (.txt, .md), detailed logging, validation status reporting

- **Multiple LLM Support**: Gemini (primary), with extensible architecture for other providers

## 📦 Quick Start

### 1. Install Dependencies

```bash
# Using uv (recommended)
uv add -r requirements.txt

# Or using pip
pip install -r requirements.txt
```

### 2. Set Environment Variables

```bash
export GEMINI_API_KEY="your-gemini-api-key"
```

### 3. Test the System

```bash
# Run the test suite
python test_system.py

# Run a quick CLI test
python cli.py test

# Test enhanced CLI features
python test_cli_enhancements.py
```

### 4. Enhanced CLI Usage

```bash
# Extract from text file (.txt or .md supported)
python cli.py extract \
  --input examples/texts/person1.txt \
  --schema examples/schemas/person_simple.json

# Extract from markdown file with detailed logging
python cli.py extract \
  --input examples/texts/sample_resume.md \
  --schema examples/schemas/person_simple.json \
  --detailed-log

# Extract from direct text input
python cli.py extract \
  --input "John Smith is a 30-year-old engineer at Google in SF" \
  --schema examples/schemas/person_simple.json

# Analyze schema complexity
python cli.py analyze-schema --schema examples/schemas/person_simple.json

# Batch processing
python cli.py batch \
  --file examples/texts/batch_input.txt \
  --schema examples/schemas/person_simple.json \
  --output batch_results.json

# Disable detailed logging for cleaner output
python cli.py extract \
  --input file.txt \
  --schema schema.json \
  --no-detailed-log
```

## 🆕 Enhanced Features

### File Input Support

- **Text Files (.txt)**: Read content from plain text files
- **Markdown Files (.md)**: Process markdown formatted content
- **Direct Input**: Use text directly as command line argument
- **Auto-detection**: System automatically detects input type

### Detailed Logging

- **Schema Analysis**: Shows complexity level (SIMPLE/MODERATE/COMPLEX)
- **Token Usage**: Displays prompt and completion token counts
- **Cost Tracking**: Shows extraction cost in USD
- **Validation Status**: Clear PASSED/FAILED validation indicators
- **Confidence Scores**: Multi-factor confidence analysis
- **Model Information**: Shows which model was selected and why

### Example Detailed Log Output

```
============================================================
EXTRACTION DETAILS
============================================================
📋 Schema Complexity: MODERATE
📏 Nesting Depth: 4
📦 Object Count: 8
📝 Literal Count: 12
🔧 Model Used: gemini-2.5-flash
🔢 Total Tokens: 1,247
   - Prompt Tokens: 892
   - Completion Tokens: 355
💰 Cost: $0.0031
🎯 Confidence: 0.89
✅ Validation: PASSED
============================================================
```

## 🏗️ System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     CLI Interface                           │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                 Router/Coordinator                          │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐           │
│  │   Simple    │ │  Moderate   │ │   Complex   │           │
│  │Coordinator  │ │Coordinator  │ │Coordinator  │           │
│  └─────────────┘ └─────────────┘ └─────────────┘           │
└─────────────────────┬───────────────────────────────────────┘
                      │
┌─────────────────────▼───────────────────────────────────────┐
│                 Shared Modules                              │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐        │
│  │Schema Parser │ │  LLM Client  │ │Prompt Builder│        │
│  └──────────────┘ └──────────────┘ └──────────────┘        │
│  ┌──────────────┐ ┌──────────────┐                         │
│  │JSON Validator│ │Confidence    │                         │
│  │              │ │Calculator    │                         │
│  └──────────────┘ └──────────────┘                         │
└─────────────────────────────────────────────────────────────┘
```

## 📊 Current Implementation Status

### ✅ Completed Components

- **Project Structure**: Complete directory structure with proper package organization
- **Schema Parser**: Full complexity analysis with depth/object counting and SIMPLE/MODERATE/COMPLEX classification
- **LLM Client**: OpenAI integration with token counting, cost calculation, and retry logic
- **JSON Validator**: Comprehensive validation with detailed error reporting and fix suggestions
- **Confidence Calculator**: Multi-factor scoring (completion, format, consistency, logprobs)
- **Prompt Builder**: DSPy-based prompt generation with fallback to manual prompt building
- **Simple Coordinator**: Complete implementation for simple extraction tasks (≤3 levels, ≤50 objects)
- **Configuration System**: Environment-based configuration with reasonable defaults
- **CLI Interface**: Full command-line interface with extract, batch, analyze, and test commands
- **Examples & Tests**: Sample schemas, texts, and comprehensive test suite

### 🔄 Next Steps (Moderate & Complex Coordinators)

- **Moderate Coordinator**: Enhanced reasoning for 4-5 level schemas with relationship inference
- **Complex Coordinator**: Advanced multi-step reasoning for deeply nested structures
- **Performance Optimization**: Caching, parallel processing, and advanced retry strategies

## 🧪 Testing

The system includes comprehensive testing:

```bash
# Full test suite
python test_system.py

# Individual CLI commands
python cli.py test                    # Quick functionality test
python cli.py analyze-schema -s examples/schemas/person_simple.json
python cli.py extract -t "test text" -s '{"type":"object","properties":{"field":{"type":"string"}}}'
```

## ⚙️ Configuration

Configure via environment variables:

```bash
# LLM Settings
export LLM_PROVIDER="gemini"
export LLM_MODEL="gemini-2.5-flash"
export LLM_TEMPERATURE="0.1"

# Extraction Settings
export CONFIDENCE_THRESHOLD="0.7"
export EXTRACTION_MAX_RETRIES="2"
export ENABLE_VALIDATION="true"

# Debug
export DEBUG="false"
export LOG_LEVEL="INFO"
```

## 📈 Performance Metrics

The system tracks comprehensive performance metrics:

- **Success Rate**: Percentage of successful extractions
- **Confidence Scores**: Multi-factor confidence analysis
- **Cost Tracking**: Token usage and API costs
- **Validation Results**: Detailed error reporting
- **Processing Time**: Performance monitoring

## 🤝 Contributing

This is an incremental development project. The Simple path is complete and functional. Next phases will implement Moderate and Complex coordinators for handling more sophisticated extraction scenarios.

## 📄 License

MIT License - See LICENSE file for details.
