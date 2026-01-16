"""
Owner Mapping Agent - Ownership Resolution.
Execution Plane agent with LLM usage.
"""
import json
from typing import List
from ..state import TranscriptState, AssignedAction
from ..config import get_llm
from .base import BaseAgent


OWNER_PROMPT = """You are an expert at assigning ownership for action items based on meeting context.

Given these action items and the meeting transcript, determine who should own each action.

Action Items:
{action_items}

Meeting Participants: {participants}

Transcript Context:
{transcript}

For each action item, assign the most appropriate owner based on:
1. Who volunteered or was assigned in the meeting
2. Who is most relevant based on their role/expertise
3. Context clues from the discussion

Respond in JSON format:
{{
  "assigned_actions": [
    {{
      "task": "Prepare the Q1 budget proposal",
      "owner": "Bob",
      "deadline": "2024-01-20",
      "confidence": 0.9
    }}
  ]
}}

Only output valid JSON, no other text."""


class OwnerMappingAgent(BaseAgent):
    """
    Ownership resolution agent using LLM.
    
    Responsibilities:
    - Assign owners to action items
    - Use transcript context + participant data
    - Output confidence scores
    """
    
    @property
    def name(self) -> str:
        return "OwnerMappingAgent"
    
    def _execute(self, state: TranscriptState) -> TranscriptState:
        """Assign owners to action items."""
        
        if not state.action_items:
            state.assigned_actions = []
            state.execution_log.append(f"[{self.name}] No action items to assign")
            return state
        
        transcript = state.cleaned_transcript or state.raw_transcript
        participants = state.metadata.participants if state.metadata else []
        
        # Format action items for prompt
        action_items_text = "\n".join([
            f"- {item.task} (deadline: {item.deadline or 'TBD'})"
            for item in state.action_items
        ])
        
        try:
            llm = get_llm(temperature=0.2)
            
            prompt = OWNER_PROMPT.format(
                action_items=action_items_text,
                participants=", ".join(participants) if participants else "Unknown",
                transcript=transcript[:4000]
            )
            response = llm.invoke(prompt)
            
            # Parse JSON response
            response_text = response.content.strip()
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
            
            data = json.loads(response_text)
            
            assigned = []
            for item in data.get("assigned_actions", []):
                assigned.append(AssignedAction(
                    task=item.get("task", ""),
                    owner=item.get("owner", "Unassigned"),
                    deadline=item.get("deadline"),
                    confidence=float(item.get("confidence", 0.7))
                ))
            
            state.assigned_actions = assigned
            
            state.execution_log.append(
                f"[{self.name}] Assigned owners to {len(assigned)} actions"
            )
            
        except json.JSONDecodeError:
            # Fallback: create unassigned entries
            state.assigned_actions = [
                AssignedAction(
                    task=item.task,
                    owner="Unassigned",
                    deadline=item.deadline,
                    confidence=0.3
                )
                for item in state.action_items
            ]
            state.execution_log.append(f"[{self.name}] JSON parse error, using fallback")
            
        except Exception as e:
            state.assigned_actions = []
            state.execution_log.append(f"[{self.name}] Error: {str(e)[:50]}")
        
        return state
    
    def _get_confidence(self, state: TranscriptState) -> float:
        if state.assigned_actions:
            return sum(a.confidence for a in state.assigned_actions) / len(state.assigned_actions)
        return 0.0
