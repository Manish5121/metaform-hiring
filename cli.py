#!/usr/bin/env python3
"""Command-line interface for the AI Text-to-JSON extraction system."""

import json
import sys
import os
from pathlib import Path
from typing import Optional, Dict, Any

project_root = Path(__file__).parent.absolute()
sys.path.insert(0, str(project_root))

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    print("Warning: python-dotenv not available, .env file won't be loaded")

# Optional imports for file format support
try:
    import PyPDF2
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

try:
    import bibtexparser
    BIB_AVAILABLE = True
except ImportError:
    BIB_AVAILABLE = False

try:
    import click
    from shared.llm_client import LLMClient
    from coordinators.simple_coordinator import SimpleCoordinator
    from shared.schema_parser import analyze_schema_complexity
except ImportError as e:
    print(f"Error importing modules: {e}")
    print("Make sure all dependencies are installed with: uv add -r requirements.txt")
    sys.exit(1)

@click.group()
@click.option('--debug', is_flag=True, help='Enable debug mode')
def cli(debug):
    """AI Text-to-JSON Extraction System"""
    if debug:
        click.echo("Debug mode enabled")

def read_input_text(input_path: str) -> str:
    """Read text from file supporting .txt, .md, .pdf, and .bib files."""
    path = Path(input_path)
    if not path.exists():
        raise FileNotFoundError(f"Input file not found: {input_path}")
    
    supported_extensions = ['.txt', '.md', '.pdf', '.bib']
    if path.suffix.lower() not in supported_extensions:
        raise ValueError(f"Unsupported file type: {path.suffix}. Supported formats: {', '.join(supported_extensions)}")
    
    file_ext = path.suffix.lower()
    
    if file_ext in ['.txt', '.md']:
        with open(path, 'r', encoding='utf-8') as f:
            return f.read().strip()
    
    elif file_ext == '.pdf':
        if not PDF_AVAILABLE:
            raise ImportError("PyPDF2 is required for PDF support. Install with: pip install PyPDF2")
        
        try:
            with open(path, 'rb') as f:
                pdf_reader = PyPDF2.PdfReader(f)
                text = ""
                for page in pdf_reader.pages:
                    text += page.extract_text() + "\n"
                return text.strip()
        except Exception as e:
            raise ValueError(f"Error reading PDF file: {str(e)}")
    
    elif file_ext == '.bib':
        if not BIB_AVAILABLE:
            raise ImportError("bibtexparser is required for BIB support. Install with: pip install bibtexparser")
        
        try:
            with open(path, 'r', encoding='utf-8') as f:
                bib_database = bibtexparser.load(f)
                
            # Convert BibTeX entries to readable text
            text_parts = []
            for entry in bib_database.entries:
                entry_text = f"Title: {entry.get('title', 'N/A')}\n"
                entry_text += f"Author: {entry.get('author', 'N/A')}\n"
                entry_text += f"Year: {entry.get('year', 'N/A')}\n"
                entry_text += f"Journal: {entry.get('journal', entry.get('booktitle', 'N/A'))}\n"
                if 'abstract' in entry:
                    entry_text += f"Abstract: {entry['abstract']}\n"
                entry_text += f"Entry Type: {entry.get('ENTRYTYPE', 'N/A')}\n"
                entry_text += "---\n"
                text_parts.append(entry_text)
            
            return "\n".join(text_parts).strip()
        except Exception as e:
            raise ValueError(f"Error reading BIB file: {str(e)}")
    
    else:
        raise ValueError(f"Unsupported file extension: {file_ext}")

def log_extraction_details(schema_dict: dict, result, model: str):
    """Log detailed extraction information."""
    click.echo("=" * 60)
    click.echo("EXTRACTION DETAILS")
    click.echo("=" * 60)
    
    analysis = analyze_schema_complexity(schema_dict)
    click.echo(f"📋 Schema Complexity: {analysis.complexity.value.upper()}")
    click.echo(f"📏 Nesting Depth: {analysis.metrics.nesting_depth}")
    click.echo(f"📦 Object Count: {analysis.metrics.object_count}")
    click.echo(f"📝 Literal Count: {analysis.metrics.literal_count}")
    click.echo(f"🔧 Model Used: {model}")
    
    if hasattr(result, 'token_usage') and result.token_usage:
        total_tokens = result.token_usage.get('total_tokens', 0)
        prompt_tokens = result.token_usage.get('prompt_tokens', 0) 
        completion_tokens = result.token_usage.get('completion_tokens', 0)
        click.echo(f"🔢 Total Tokens: {total_tokens}")
        click.echo(f"   - Prompt Tokens: {prompt_tokens}")
        click.echo(f"   - Completion Tokens: {completion_tokens}")
    
    if hasattr(result, 'cost'):
        click.echo(f"💰 Cost: ${result.cost:.4f}")
    
    if hasattr(result, 'confidence'):
        click.echo(f"🎯 Confidence: {result.confidence.overall_confidence:.2f}")
    
    if hasattr(result, 'validation_result'):
        if result.validation_result.is_valid:
            click.echo(click.style("✅ Validation: PASSED", fg='green'))
        else:
            click.echo(click.style("❌ Validation: FAILED", fg='red'))
            click.echo("   Validation Errors:")
            for error in result.validation_result.errors:
                click.echo(f"     - {error}")
    
    click.echo("=" * 60)

@cli.command()
@click.option('--input', '-i', required=True, help='Text input: direct text, or path to .txt/.md/.pdf/.bib file')
@click.option('--schema', '-s', required=True, help='JSON schema file path or inline JSON')
@click.option('--output', '-o', help='Output file path (optional)')
@click.option('--context', '-c', help='Additional context for extraction')
@click.option('--model', '-m', default='gemini-2.5-pro', help='LLM model to use')
@click.option('--detailed-log/--no-detailed-log', default=True, help='Show detailed extraction logs')
def extract(input: str, schema: str, output: Optional[str], context: Optional[str], model: str, detailed_log: bool):
    """Extract structured JSON from text using simple coordinator.
    
    Supported file formats:
    - .txt: Plain text files
    - .md: Markdown files  
    - .pdf: PDF documents (requires PyPDF2)
    - .bib: BibTeX bibliography files (requires bibtexparser)
    """
    
    try:
        if os.path.isfile(input):
            text = read_input_text(input)
            click.echo(f"📖 Reading from file: {input}")
        else:
            text = input
            click.echo("📝 Using direct text input")
        
        if os.path.isfile(schema):
            with open(schema, 'r') as f:
                schema_dict = json.load(f)
            click.echo(f"📋 Schema loaded from: {schema}")
        else:
            schema_dict = json.loads(schema)
            click.echo("📋 Using direct schema input")
        
        llm_client = LLMClient(model=model)
        coordinator = SimpleCoordinator(llm_client)
        
        click.echo("🚀 Starting extraction...")
        result = coordinator.extract(
            text=text,
            schema=schema_dict,
            context=context
        )
        
        if detailed_log:
            log_extraction_details(schema_dict, result, model)
        
        if result.success:
            click.echo(click.style("\n✅ EXTRACTION SUCCESSFUL!", fg='green', bold=True))
            
            json_output = json.dumps(result.extracted_json, indent=2)
            
            if output:
                with open(output, 'w') as f:
                    f.write(json_output)
                click.echo(f"💾 Results saved to: {output}")
            else:
                click.echo("\n📄 EXTRACTED JSON:")
                click.echo("-" * 40)
                click.echo(json_output)
                click.echo("-" * 40)
        else:
            click.echo(click.style("\n❌ EXTRACTION FAILED!", fg='red', bold=True))
            click.echo(f"💥 Error: {result.error_message}")
    
    except Exception as e:
        click.echo(click.style(f"💥 Error: {str(e)}", fg='red'))
        sys.exit(1)

@cli.command()
@click.option('--file', '-f', required=True, help='File containing texts to process (one per line)')
@click.option('--schema', '-s', required=True, help='JSON schema file path or inline JSON')
@click.option('--output', '-o', help='Output file path (optional)')
@click.option('--model', '-m', default='gemini-2.5-pro', help='LLM model to use')
def batch(file: str, schema: str, output: Optional[str], model: str):
    """Extract from multiple texts in batch mode."""
    
    try:
        with open(file, 'r') as f:
            texts = [line.strip() for line in f if line.strip()]
        
        if os.path.isfile(schema):
            with open(schema, 'r') as f:
                schema_dict = json.load(f)
        else:
            schema_dict = json.loads(schema)
        
        llm_client = LLMClient(model=model)
        coordinator = SimpleCoordinator(llm_client)
        
        click.echo(f"🔄 Processing {len(texts)} texts...")
        results = []
        total_cost = 0.0
        success_count = 0
        total_confidence = 0.0
        
        for i, text in enumerate(texts):
            click.echo(f"Processing text {i+1}/{len(texts)}...", nl=False)
            result = coordinator.extract(text, schema_dict)
            results.append(result)
            
            if result.success:
                success_count += 1
                total_confidence += result.confidence.overall_confidence
                click.echo(" ✅")
            else:
                click.echo(" ❌")
            
            total_cost += result.cost
        
        success_rate = success_count / len(texts) if texts else 0
        avg_confidence = total_confidence / success_count if success_count > 0 else 0
        
        click.echo(f"✅ Processed {len(texts)} texts")
        click.echo(f"📊 Success rate: {success_rate:.1%}")
        click.echo(f"💰 Total cost: ${total_cost:.4f}")
        click.echo(f"🎯 Average confidence: {avg_confidence:.2f}")
        
        output_data = []
        for i, result in enumerate(results):
            output_data.append({
                "index": i,
                "text": texts[i],
                "success": result.success,
                "extracted_json": result.extracted_json,
                "confidence": result.confidence.overall_confidence,
                "error": result.error_message
            })
        
        json_output = json.dumps(output_data, indent=2)
        
        if output:
            with open(output, 'w') as f:
                f.write(json_output)
            click.echo(f"💾 Results saved to: {output}")
        else:
            click.echo("\n📄 BATCH RESULTS:")
            click.echo(json_output)
    
    except Exception as e:
        click.echo(click.style(f"💥 Error: {str(e)}", fg='red'))
        sys.exit(1)

@cli.command()
@click.option('--schema', '-s', required=True, help='JSON schema file path or inline JSON')
def analyze_schema(schema: str):
    """Analyze schema complexity and get routing information."""
    
    try:
        if os.path.isfile(schema):
            with open(schema, 'r') as f:
                schema_dict = json.load(f)
        else:
            schema_dict = json.loads(schema)
        
        result = analyze_schema_complexity(schema_dict)
        
        click.echo("📋 SCHEMA ANALYSIS")
        click.echo("=" * 40)
        click.echo(f"🏷️  Complexity Level: {result.complexity.value.upper()}")
        click.echo(f"📏 Nesting Depth: {result.metrics.nesting_depth}")
        click.echo(f"📦 Object Count: {result.metrics.object_count}")
        click.echo(f"📝 Literal Count: {result.metrics.literal_count}")
        click.echo(f"🔢 Enum Count: {result.metrics.enum_count}")
        click.echo(f"✅ Required Fields: {len(result.metrics.required_fields)}")
        click.echo(f"🔀 Conditional Patterns: {result.metrics.conditional_patterns}")
        click.echo("=" * 40)
        
        if result.complexity.value == "simple":
            click.echo(click.style("✅ Can use Simple Coordinator", fg='green'))
        elif result.complexity.value == "moderate":
            click.echo(click.style("⚠️  Should use Moderate Coordinator", fg='yellow'))
        else:
            click.echo(click.style("🚨 Requires Complex Coordinator", fg='red'))
    
    except Exception as e:
        click.echo(click.style(f"💥 Error: {str(e)}", fg='red'))
        sys.exit(1)

@cli.command()
def test():
    """Run a simple test extraction."""
    
    test_text = """
    John Smith is a software engineer at Google. He is 30 years old and lives in San Francisco.
    His email is john.smith@gmail.com and his phone number is (555) 123-4567.
    """
    
    test_schema = {
        "type": "object",
        "properties": {
            "name": {"type": "string"},
            "age": {"type": "integer"},
            "occupation": {"type": "string"},
            "company": {"type": "string"},
            "location": {"type": "string"},
            "email": {"type": "string"},
            "phone": {"type": "string"}
        },
        "required": ["name", "age", "occupation"]
    }
    
    try:
        llm_client = LLMClient(model="gemini-2.5-pro")
        coordinator = SimpleCoordinator(llm_client)
        
        click.echo("🧪 Running test extraction...")
        result = coordinator.extract(test_text, test_schema)
        
        if result.success:
            click.echo(click.style("✅ Test passed!", fg='green'))
            click.echo("📄 Extracted JSON:")
            click.echo(json.dumps(result.extracted_json, indent=2))
        else:
            click.echo(click.style("❌ Test failed!", fg='red'))
            click.echo(f"💥 Error: {result.error_message}")
    
    except Exception as e:
        click.echo(click.style(f"💥 Test error: {str(e)}", fg='red'))
        sys.exit(1)

if __name__ == '__main__':
    cli()
