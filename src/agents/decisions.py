"""
Decision Extraction Agent - Explicit Decision Identifier.
Execution Plane agent with LLM usage.
"""
import json
from typing import List
from ..state import TranscriptState, Decision
from ..config import get_llm
from .base import BaseAgent


DECISION_PROMPT = """You are an expert at identifying decisions from meeting transcripts.

Extract ONLY explicit, finalized decisions from this transcript. Ignore:
- Suggestions that weren't agreed upon
- Discussions without conclusions
- Tentative plans that need confirmation

Transcript:
{transcript}

For each decision found, provide:
1. The decision statement
2. Confidence score (0.0-1.0)
3. The source text that indicates this decision

Respond in JSON format:
{{
  "decisions": [
    {{
      "decision": "We will proceed with Option A for the Q1 roadmap",
      "confidence": 0.9,
      "source_span": "Alice: Let's go with Option A. Bob: Agreed."
    }}
  ]
}}

If no clear decisions were made, return an empty list.
Only output valid JSON, no other text."""


class DecisionExtractionAgent(BaseAgent):
    """
    Explicit decision identifier using LLM.
    
    Responsibilities:
    - Extract only finalized decisions
    - Ignore suggestions or discussions
    """
    
    @property
    def name(self) -> str:
        return "DecisionExtractionAgent"
    
    def _execute(self, state: TranscriptState) -> TranscriptState:
        """Extract decisions from transcript."""
        
        transcript = state.cleaned_transcript or state.raw_transcript
        
        try:
            llm = get_llm(temperature=0.2)
            
            prompt = DECISION_PROMPT.format(transcript=transcript[:8000])
            response = llm.invoke(prompt)
            
            # Parse JSON response
            response_text = response.content.strip()
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
            
            data = json.loads(response_text)
            
            decisions = []
            for d in data.get("decisions", []):
                decisions.append(Decision(
                    decision=d.get("decision", ""),
                    confidence=float(d.get("confidence", 0.8)),
                    source_span=d.get("source_span", "")
                ))
            
            state.decisions = decisions
            
            state.execution_log.append(
                f"[{self.name}] Extracted {len(decisions)} decisions"
            )
            
        except json.JSONDecodeError:
            state.decisions = []
            state.execution_log.append(f"[{self.name}] JSON parse error")
            
        except Exception as e:
            state.decisions = []
            state.execution_log.append(f"[{self.name}] Error: {str(e)[:50]}")
        
        return state
    
    def _get_confidence(self, state: TranscriptState) -> float:
        if state.decisions:
            return sum(d.confidence for d in state.decisions) / len(state.decisions)
        return 0.0
