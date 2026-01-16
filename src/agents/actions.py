"""
Action Item Extraction Agent - Task Identification.
Execution Plane agent with LLM usage.
"""
import json
from typing import List
from ..state import TranscriptState, ActionItem
from ..config import get_llm
from .base import BaseAgent


ACTION_PROMPT = """You are an expert at identifying action items from meeting transcripts.

Extract all actionable tasks from this transcript. For each action item:
1. Identify the specific task
2. Split compound actions into separate items
3. Infer deadlines if mentioned (use YYYY-MM-DD format)
4. Provide context about why this action is needed
5. Rate your confidence (0.0-1.0)

Transcript:
{transcript}

Meeting date for reference: {meeting_date}

Respond in JSON format:
{{
  "action_items": [
    {{
      "task": "Prepare the Q1 budget proposal",
      "deadline": "2024-01-20",
      "context": "Needed for the board meeting next week",
      "confidence": 0.85,
      "source_span": "Bob: I'll prepare the budget by Friday"
    }}
  ]
}}

Only output valid JSON, no other text."""


class ActionItemAgent(BaseAgent):
    """
    Task identification agent using LLM.
    
    Responsibilities:
    - Extract actionable tasks
    - Split compound actions
    - Infer deadlines if possible
    """
    
    @property
    def name(self) -> str:
        return "ActionItemAgent"
    
    def _execute(self, state: TranscriptState) -> TranscriptState:
        """Extract action items from transcript."""
        
        transcript = state.cleaned_transcript or state.raw_transcript
        meeting_date = state.metadata.date if state.metadata else "Unknown"
        
        try:
            llm = get_llm(temperature=0.2)
            
            prompt = ACTION_PROMPT.format(
                transcript=transcript[:8000],
                meeting_date=meeting_date
            )
            response = llm.invoke(prompt)
            
            # Parse JSON response
            response_text = response.content.strip()
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
            
            data = json.loads(response_text)
            
            action_items = []
            for item in data.get("action_items", []):
                action_items.append(ActionItem(
                    task=item.get("task", ""),
                    deadline=item.get("deadline"),
                    context=item.get("context", ""),
                    confidence=float(item.get("confidence", 0.8)),
                    source_span=item.get("source_span", "")
                ))
            
            state.action_items = action_items
            
            state.execution_log.append(
                f"[{self.name}] Extracted {len(action_items)} action items"
            )
            
        except json.JSONDecodeError:
            state.action_items = []
            state.execution_log.append(f"[{self.name}] JSON parse error")
            
        except Exception as e:
            state.action_items = []
            state.execution_log.append(f"[{self.name}] Error: {str(e)[:50]}")
        
        return state
    
    def _get_confidence(self, state: TranscriptState) -> float:
        if state.action_items:
            return sum(a.confidence for a in state.action_items) / len(state.action_items)
        return 0.0
