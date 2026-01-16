"""
Follow-up Email Drafting Agent - Communication Generator.
Execution Plane agent with LLM usage.
"""
import json
from typing import List, Dict
from ..state import TranscriptState, Email
from ..config import get_llm
from .base import BaseAgent


EMAIL_PROMPT = """You are an expert at writing professional follow-up emails after meetings.

Generate a personalized follow-up email for {owner} based on their assigned action items.

Owner: {owner}
Their Action Items:
{action_items}

Meeting Summary:
{summary}

Meeting Date: {meeting_date}

Write a professional, action-focused email that:
1. Thanks them for participating
2. Clearly lists their action items with deadlines
3. Offers to help if needed
4. Is concise and professional

Respond in JSON format:
{{
  "to": "{owner}",
  "subject": "Follow-up: Action Items from [Meeting Title]",
  "body": "Email body here..."
}}

Only output valid JSON, no other text."""


class EmailDraftingAgent(BaseAgent):
    """
    Communication generator using LLM.
    
    Responsibilities:
    - Generate personalized emails per owner
    - Professional, action-focused tone
    - One email per owner
    """
    
    @property
    def name(self) -> str:
        return "EmailDraftingAgent"
    
    def _execute(self, state: TranscriptState) -> TranscriptState:
        """Generate follow-up emails for each owner."""
        
        if not state.assigned_actions:
            state.emails = []
            state.execution_log.append(f"[{self.name}] No assigned actions for emails")
            return state
        
        # Group actions by owner
        actions_by_owner: Dict[str, List] = {}
        for action in state.assigned_actions:
            owner = action.owner
            if owner not in actions_by_owner:
                actions_by_owner[owner] = []
            actions_by_owner[owner].append(action)
        
        # Generate email for each owner
        emails = []
        summary = state.summary_output.summary if state.summary_output else "Meeting summary not available"
        meeting_date = state.metadata.date if state.metadata else "Recent meeting"
        
        llm = get_llm(temperature=0.4)
        
        for owner, actions in actions_by_owner.items():
            if owner == "Unassigned":
                continue  # Skip unassigned items
            
            try:
                # Format action items for this owner
                action_items_text = "\n".join([
                    f"- {a.task} (deadline: {a.deadline or 'TBD'})"
                    for a in actions
                ])
                
                prompt = EMAIL_PROMPT.format(
                    owner=owner,
                    action_items=action_items_text,
                    summary=summary[:500],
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
                
                emails.append(Email(
                    to=data.get("to", owner),
                    subject=data.get("subject", f"Follow-up: Action Items"),
                    body=data.get("body", "")
                ))
                
            except Exception as e:
                # Create a basic fallback email
                emails.append(Email(
                    to=owner,
                    subject=f"Follow-up: Your Action Items from {meeting_date}",
                    body=self._generate_fallback_email(owner, actions, meeting_date)
                ))
        
        state.emails = emails
        state.execution_log.append(
            f"[{self.name}] Generated {len(emails)} follow-up emails"
        )
        
        return state
    
    def _generate_fallback_email(self, owner: str, actions: List, meeting_date: str) -> str:
        """Generate a simple fallback email if LLM fails."""
        action_list = "\n".join([
            f"• {a.task} - Due: {a.deadline or 'TBD'}"
            for a in actions
        ])
        
        return f"""Hi {owner},

Thank you for participating in our meeting on {meeting_date}.

Here are your action items:

{action_list}

Please let me know if you have any questions.

Best regards"""
