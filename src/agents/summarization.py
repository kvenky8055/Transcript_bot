"""
Summarization Agent - Executive Summary Generator.
Execution Plane agent with LLM usage.
"""
import json
from ..state import TranscriptState, SummaryOutput
from ..config import get_llm
from .base import BaseAgent


SUMMARY_PROMPT = """You are an expert meeting summarizer. Generate an executive summary of this meeting transcript.

Transcript:
{transcript}

Provide:
1. A concise executive summary (2-3 paragraphs)
2. Key topics discussed (as a list)
3. Your confidence score (0.0-1.0) based on transcript clarity

Respond in JSON format:
{{
  "summary": "Executive summary here...",
  "key_topics": ["Topic 1", "Topic 2", "Topic 3"],
  "confidence": 0.85
}}

Only output valid JSON, no other text."""


class SummarizationAgent(BaseAgent):
    """
    Executive summary generator using LLM.
    
    Responsibilities:
    - Produce high-level meeting summary
    - Identify key discussion topics
    - Avoid action-level detail
    """
    
    @property
    def name(self) -> str:
        return "SummarizationAgent"
    
    def _execute(self, state: TranscriptState) -> TranscriptState:
        """Generate executive summary from transcript."""
        
        # Use cleaned transcript
        transcript = state.cleaned_transcript or state.raw_transcript
        
        try:
            llm = get_llm(temperature=0.3)
            
            prompt = SUMMARY_PROMPT.format(transcript=transcript[:8000])
            response = llm.invoke(prompt)
            
            # Parse JSON response
            response_text = response.content.strip()
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
            
            data = json.loads(response_text)
            
            state.summary_output = SummaryOutput(
                summary=data.get("summary", ""),
                key_topics=data.get("key_topics", []),
                confidence=float(data.get("confidence", 0.8))
            )
            
        except json.JSONDecodeError as e:
            # Fallback: try to extract summary from non-JSON response
            state.summary_output = SummaryOutput(
                summary=response.content if 'response' in dir() else "Summary generation failed",
                key_topics=[],
                confidence=0.5
            )
            state.execution_log.append(f"[{self.name}] JSON parse error, using fallback")
            
        except Exception as e:
            state.summary_output = SummaryOutput(
                summary="",
                key_topics=[],
                confidence=0.0
            )
            state.error = f"Summarization failed: {str(e)}"
        
        return state
    
    def _get_confidence(self, state: TranscriptState) -> float:
        if state.summary_output:
            return state.summary_output.confidence
        return 0.0
