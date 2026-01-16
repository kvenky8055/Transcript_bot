"""
Planning Agent - Dynamic Execution Planner.
Control Plane agent that decides which execution agents to run.
"""
import json
from ..state import TranscriptState, PlanningOutput
from ..config import get_llm
from .base import BaseAgent


PLANNING_PROMPT = """Analyze this meeting transcript and determine which processing agents should run.

Available agents:
- summary: Generate executive summary (always recommended)
- decisions: Extract explicit decisions made
- actions: Extract action items with deadlines
- owners: Assign owners to action items
- emails: Generate follow-up emails

Transcript:
{transcript}

Based on the content, determine which agents are necessary.
- If there are action items, include: actions, owners, emails
- If there are decisions, include: decisions
- Always include: summary

Respond in JSON format:
{{
  "run_agents": ["summary", "decisions", "actions", "owners", "emails"],
  "skip_agents": [],
  "rationale": "Brief explanation of why these agents are needed"
}}

Only output valid JSON, no other text."""


class PlanningAgent(BaseAgent):
    """
    Dynamic execution planner using light LLM reasoning.
    
    Responsibilities:
    - Decide which execution agents are required
    - Skip unnecessary agents
    - Optimize execution order
    """
    
    @property
    def name(self) -> str:
        return "PlanningAgent"
    
    def _execute(self, state: TranscriptState) -> TranscriptState:
        """Analyze transcript and create execution plan."""
        
        # Use cleaned transcript if available, otherwise raw
        transcript = state.cleaned_transcript or state.raw_transcript
        
        # Truncate for planning (first 2000 chars is enough for planning)
        planning_transcript = transcript[:2000]
        
        try:
            llm = get_llm(temperature=0.1)
            
            prompt = PLANNING_PROMPT.format(transcript=planning_transcript)
            response = llm.invoke(prompt)
            
            # Parse JSON response
            response_text = response.content.strip()
            # Handle potential markdown code blocks
            if response_text.startswith("```"):
                response_text = response_text.split("```")[1]
                if response_text.startswith("json"):
                    response_text = response_text[4:]
            
            plan_data = json.loads(response_text)
            
            state.planning_output = PlanningOutput(
                run_agents=plan_data.get("run_agents", ["summary"]),
                skip_agents=plan_data.get("skip_agents", []),
                rationale=plan_data.get("rationale", "")
            )
            
        except json.JSONDecodeError:
            # Default to running all agents if parsing fails
            state.planning_output = PlanningOutput(
                run_agents=["summary", "decisions", "actions", "owners", "emails"],
                skip_agents=[],
                rationale="Default plan (parsing failed)"
            )
            
        except Exception as e:
            # On any error, use default plan
            state.planning_output = PlanningOutput(
                run_agents=["summary", "decisions", "actions", "owners", "emails"],
                skip_agents=[],
                rationale=f"Default plan (error: {str(e)[:50]})"
            )
        
        state.execution_log.append(
            f"[{self.name}] Plan created: {state.planning_output.run_agents}"
        )
        
        return state
    
    def should_run_agent(self, state: TranscriptState, agent_name: str) -> bool:
        """Check if a specific agent should run based on the plan."""
        if state.planning_output is None:
            return True  # Default to running if no plan
        return agent_name in state.planning_output.run_agents
