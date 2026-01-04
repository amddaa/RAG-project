"""
LLM Client - Google AI Studio (Gemini) Integration

Uses Gemini 2.0 Flash by default - the cheapest and fastest option.
Pricing: ~$0.10/1M input tokens, ~$0.40/1M output tokens

To use:
1. Get API key from https://aistudio.google.com/apikey
2. Set GOOGLE_API_KEY in .env file
"""
from __future__ import annotations

import os
from typing import Generator, Optional
from pathlib import Path

# Load .env file
# Load .env file
try:
    from dotenv import load_dotenv, find_dotenv
    
    # Strategy 1: Explicit path relative to this file
    env_path = Path(__file__).parent.parent / ".env"
    print(f"DEBUG: Trying to load .env from explicit path: {env_path}")
    loaded_explicit = load_dotenv(env_path)
    print(f"DEBUG: Explicit load result: {loaded_explicit}")
    
    # Strategy 2: Current working directory (usually works for streamlit run app.py)
    if not os.environ.get("GOOGLE_API_KEY"):
        print(f"DEBUG: Loading from CWD: {os.getcwd()}")
        loaded_cwd = load_dotenv()
        print(f"DEBUG: CWD load result: {loaded_cwd}")
        
    # Strategy 3: Find dotenv
    if not os.environ.get("GOOGLE_API_KEY"):
        found_path = find_dotenv()
        print(f"DEBUG: Found dotenv at: {found_path}")
        if found_path:
            load_dotenv(found_path)
            
except ImportError:
    print("DEBUG: python-dotenv NOT installed. Cannot load .env file.")
except Exception as e:
    print(f"DEBUG: Error loading .env: {e}")

# Google AI SDK
try:
    import google.generativeai as genai
    GOOGLE_AVAILABLE = True
except ImportError:
    GOOGLE_AVAILABLE = False
    print("WARNING: google-generativeai not installed. Run: pip install google-generativeai")

# Configuration
GOOGLE_API_KEY = os.environ.get("GOOGLE_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.0-flash")

print(f"DEBUG: GOOGLE_AVAILABLE={GOOGLE_AVAILABLE}")
print(f"DEBUG: GOOGLE_API_KEY present={bool(GOOGLE_API_KEY)}")
if GOOGLE_API_KEY:
    print(f"DEBUG: GOOGLE_API_KEY len={len(GOOGLE_API_KEY)} start={GOOGLE_API_KEY[:4]}...")

# Fallback to Ollama
OLLAMA_URL = os.environ.get("OLLAMA_URL", "http://localhost:11434/api/generate")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama3.2:1b")


class LLMError(RuntimeError):
    """Raised when LLM request fails."""
    pass


def _configure_google():
    """Configure Google AI with API key."""
    if not GOOGLE_API_KEY or GOOGLE_API_KEY == "your_api_key_here":
        raise LLMError(
            "GOOGLE_API_KEY not configured. "
            "Get your key from https://aistudio.google.com/apikey "
            "and add it to .env file."
        )
    genai.configure(api_key=GOOGLE_API_KEY)


def generate_with_gemini(
    prompt: str,
    model: Optional[str] = None,
    options: Optional[dict] = None,
    stream: bool = False
) -> str:
    """
    Generate text using Google Gemini API.
    
    Args:
        prompt: The input prompt
        model: Model name (default: gemini-2.0-flash)
        options: Generation options (temperature, max_output_tokens, etc.)
        stream: Whether to stream (not fully implemented, returns full response)
    
    Returns:
        Generated text
    """
    if not GOOGLE_AVAILABLE:
        raise LLMError("google-generativeai package not installed")
    
    _configure_google()
    
    model_name = model or GEMINI_MODEL
    
    # Build generation config
    generation_config = {
        "temperature": 0.3,
        "max_output_tokens": 2048,
    }
    
    if options:
        if "temperature" in options:
            generation_config["temperature"] = options["temperature"]
        if "num_predict" in options:
            generation_config["max_output_tokens"] = options["num_predict"]
        if "max_output_tokens" in options:
            generation_config["max_output_tokens"] = options["max_output_tokens"]
    
    try:
        model_instance = genai.GenerativeModel(
            model_name=model_name,
            generation_config=generation_config
        )
        
        response = model_instance.generate_content(prompt)
        
        if response.text:
            return response.text
        else:
            # Handle blocked responses
            if response.prompt_feedback:
                raise LLMError(f"Response blocked: {response.prompt_feedback}")
            return ""
            
    except Exception as e:
        raise LLMError(f"Gemini API error: {e}") from e


def stream_generate_gemini(
    prompt: str,
    model: Optional[str] = None,
    options: Optional[dict] = None
) -> Generator[str, None, None]:
    """
    Stream generate text using Google Gemini API.
    
    Yields text chunks as they become available.
    """
    if not GOOGLE_AVAILABLE:
        raise LLMError("google-generativeai package not installed")
    
    _configure_google()
    
    model_name = model or GEMINI_MODEL
    
    generation_config = {
        "temperature": 0.3,
        "max_output_tokens": 2048,
    }
    
    if options:
        if "temperature" in options:
            generation_config["temperature"] = options["temperature"]
        if "num_predict" in options:
            generation_config["max_output_tokens"] = options["num_predict"]
    
    try:
        model_instance = genai.GenerativeModel(
            model_name=model_name,
            generation_config=generation_config
        )
        
        response = model_instance.generate_content(prompt, stream=True)
        
        for chunk in response:
            if chunk.text:
                yield chunk.text
                
    except Exception as e:
        raise LLMError(f"Gemini streaming error: {e}") from e


def generate_with_ollama(
    prompt: str,
    model: Optional[str] = None,
    options: Optional[dict] = None,
    stream: bool = False
) -> str:
    """Fallback: Generate using local Ollama."""
    import requests
    
    model = model or OLLAMA_MODEL
    final_options = {"temperature": 0.2, "num_predict": 2048}
    if options:
        final_options.update(options)
    
    payload = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": final_options,
        "keep_alive": "5m",
    }
    
    try:
        resp = requests.post(OLLAMA_URL, json=payload, timeout=600)
        if resp.status_code != 200:
            raise LLMError(f"Ollama error: {resp.status_code} {resp.text}")
        return resp.json().get("response", "")
    except Exception as e:
        raise LLMError(f"Ollama request failed: {e}") from e


def stream_generate(
    prompt: str,
    model: Optional[str] = None,
    options: Optional[dict] = None,
    stream: bool = True
) -> Generator[str, None, None]:
    """
    Stream generate text - uses Gemini if available, falls back to Ollama.
    """
    # Try Gemini first
    if GOOGLE_AVAILABLE and GOOGLE_API_KEY and GOOGLE_API_KEY != "your_api_key_here":
        try:
            for chunk in stream_generate_gemini(prompt, model, options):
                yield chunk
            return
        except LLMError as e:
            print(f"Gemini failed, falling back to Ollama: {e}")
    
    # Fallback to Ollama (non-streaming for simplicity)
    result = generate_with_ollama(prompt, model, options)
    yield result


def generate(
    prompt: str,
    model: Optional[str] = None,
    options: Optional[dict] = None,
    stream: bool = False
) -> str:
    """
    Generate text - uses Gemini if available, falls back to Ollama.
    
    This is the main function used by all agents.
    """
    # Try Gemini first - DISABLED per user request
    # if GOOGLE_AVAILABLE and GOOGLE_API_KEY and GOOGLE_API_KEY != "your_api_key_here":
    #    try:
    #        return generate_with_gemini(prompt, model, options, stream)
    #    except LLMError as e:
    #        print(f"DEBUG: Gemini failed, falling back to Ollama: {e}")
    # else:
    #    print(f"DEBUG: Skipping Gemini. Avail={GOOGLE_AVAILABLE}, KeyPresent={bool(GOOGLE_API_KEY)}")
    
    # Force Fallback to Ollama
    print("DEBUG: Using Ollama (Gemini disabled)")
    return generate_with_ollama(prompt, model, options, stream)


# For backward compatibility
DEFAULT_MODEL = GEMINI_MODEL if (GOOGLE_AVAILABLE and GOOGLE_API_KEY) else OLLAMA_MODEL

__all__ = [
    "stream_generate",
    "generate",
    "generate_with_gemini",
    "generate_with_ollama",
    "LLMError",
    "DEFAULT_MODEL",
    "GEMINI_MODEL",
    "GOOGLE_API_KEY"
]
