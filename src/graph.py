"""
LangGraph Orchestration for the Notepad Transcript Automation System.
Implements the DAG flow defined in AGENTS.md.
"""
from typing import Dict, Any, TypedDict, Annotated, Literal
from langgraph.graph import StateGraph, END
from pydantic import BaseModel

from .state import TranscriptState, create_initial_state
from .agents import (
    SupervisorAgent,
    PlanningAgent,
    QualityAgent,
    PreprocessingAgent,
    SummarizationAgent,
    DecisionExtractionAgent,
    ActionItemAgent,
    OwnerMappingAgent,
    EmailDraftingAgent,
)
from .config import MAX_RETRIES


# Initialize agents
supervisor = SupervisorAgent()
planning = PlanningAgent()
quality = QualityAgent()
preprocessing = PreprocessingAgent()
summarization = SummarizationAgent()
decision_extraction = DecisionExtractionAgent()
action_item = ActionItemAgent()
owner_mapping = OwnerMappingAgent()
email_drafting = EmailDraftingAgent()


def preprocess_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Preprocessing node - clean and chunk transcript."""
    ts = TranscriptState(**state)
    ts = preprocessing.run(ts)
    return ts.model_dump()


def supervisor_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Supervisor node - validate and initialize."""
    ts = TranscriptState(**state)
    ts = supervisor.run(ts)
    return ts.model_dump()


def planning_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Planning node - decide which agents to run."""
    ts = TranscriptState(**state)
    ts = planning.run(ts)
    return ts.model_dump()


def summarization_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Summarization node - generate executive summary."""
    ts = TranscriptState(**state)
    if planning.should_run_agent(ts, "summary"):
        ts = summarization.run(ts)
    return ts.model_dump()


def decision_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Decision extraction node."""
    ts = TranscriptState(**state)
    if planning.should_run_agent(ts, "decisions"):
        ts = decision_extraction.run(ts)
    return ts.model_dump()


def action_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Action item extraction node."""
    ts = TranscriptState(**state)
    if planning.should_run_agent(ts, "actions"):
        ts = action_item.run(ts)
    return ts.model_dump()


def owner_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Owner mapping node."""
    ts = TranscriptState(**state)
    if planning.should_run_agent(ts, "owners"):
        ts = owner_mapping.run(ts)
    return ts.model_dump()


def email_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Email drafting node."""
    ts = TranscriptState(**state)
    if planning.should_run_agent(ts, "emails"):
        ts = email_drafting.run(ts)
    return ts.model_dump()


def quality_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """Quality validation node."""
    ts = TranscriptState(**state)
    ts = quality.run(ts)
    return ts.model_dump()


def should_retry(state: Dict[str, Any]) -> Literal["retry", "end"]:
    """Determine if retry is needed."""
    ts = TranscriptState(**state)
    
    if ts.status == "failed":
        return "end"
    
    if ts.status == "needs_retry" and ts.retry_count < MAX_RETRIES:
        return "retry"
    
    return "end"


def create_workflow() -> StateGraph:
    """
    Create the LangGraph workflow.
    
    Flow:
    START → Preprocessing → Supervisor → Planning
          → [Parallel: Summarization, Decisions, Actions]
          → Owner Mapping → Email Drafting → Quality → END
    """
    
    # Create workflow with dict state
    workflow = StateGraph(dict)
    
    # Add nodes
    workflow.add_node("preprocess", preprocess_node)
    workflow.add_node("supervisor", supervisor_node)
    workflow.add_node("planning", planning_node)
    workflow.add_node("summarize", summarization_node)
    workflow.add_node("decisions", decision_node)
    workflow.add_node("actions", action_node)
    workflow.add_node("owners", owner_node)
    workflow.add_node("emails", email_node)
    workflow.add_node("quality", quality_node)
    
    # Define edges (sequential for now, parallel would require more complex setup)
    workflow.set_entry_point("preprocess")
    workflow.add_edge("preprocess", "supervisor")
    workflow.add_edge("supervisor", "planning")
    workflow.add_edge("planning", "summarize")
    workflow.add_edge("summarize", "decisions")
    workflow.add_edge("decisions", "actions")
    workflow.add_edge("actions", "owners")
    workflow.add_edge("owners", "emails")
    workflow.add_edge("emails", "quality")
    
    # Conditional edge for retry
    workflow.add_conditional_edges(
        "quality",
        should_retry,
        {
            "retry": "supervisor",
            "end": END
        }
    )
    
    return workflow


def compile_workflow():
    """Compile and return the workflow."""
    workflow = create_workflow()
    return workflow.compile()


def process_transcript(transcript: str) -> TranscriptState:
    """
    Process a transcript through the entire workflow.
    
    Args:
        transcript: Raw meeting transcript text
        
    Returns:
        TranscriptState with all processed outputs
    """
    # Create initial state
    initial_state = create_initial_state(transcript)
    
    # Compile and run workflow
    app = compile_workflow()
    
    # Run the workflow with higher recursion limit to handle retries
    result = app.invoke(initial_state.model_dump(), config={"recursion_limit": 100})
    
    # Return as TranscriptState
    return TranscriptState(**result)
