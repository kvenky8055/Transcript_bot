"""
Configuration and LLM setup for the Notepad Transcript Automation System.
Uses OpenRouter for model access.
"""
import os
from dotenv import load_dotenv
from langchain_openai import ChatOpenAI

# Load environment variables
load_dotenv()

# LLM Configuration
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL_NAME = "google/gemini-2.0-flash-001"  # Using Gemini via OpenRouter

# Confidence thresholds
CONFIDENCE_THRESHOLD = 0.7
HUMAN_REVIEW_THRESHOLD = 0.5

# Retry configuration
MAX_RETRIES = 3


def get_llm(temperature: float = 0.3) -> ChatOpenAI:
    """Get configured LLM instance via OpenRouter."""
    if not OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY not found in environment variables")
    
    return ChatOpenAI(
        model=MODEL_NAME,
        openai_api_key=OPENROUTER_API_KEY,
        openai_api_base="https://openrouter.ai/api/v1",
        temperature=temperature,
        default_headers={
            "HTTP-Referer": "https://github.com/transcript-bot",  # Required by OpenRouter
            "X-Title": "Transcript Bot"
        }
    )
