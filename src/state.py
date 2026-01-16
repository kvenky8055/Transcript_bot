"""
Shared state models for the Notepad Transcript Automation System.
All agents communicate via these typed state structures.
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field
from datetime import datetime
import operator
from typing import Annotated


# --- Output Contract Models ---

class Decision(BaseModel):
    """Single decision extracted from transcript."""
    decision: str
    confidence: float = Field(ge=0.0, le=1.0)
    source_span: str = ""


class ActionItem(BaseModel):
    """Single action item extracted from transcript."""
    task: str
    deadline: Optional[str] = None  # YYYY-MM-DD format
    context: str = ""
    confidence: float = Field(ge=0.0, le=1.0)
    source_span: str = ""


class AssignedAction(BaseModel):
    """Action item with owner assigned."""
    task: str
    owner: str
    deadline: Optional[str] = None
    confidence: float = Field(ge=0.0, le=1.0)


class Email(BaseModel):
    """Follow-up email draft."""
    to: str
    subject: str
    body: str


class SummaryOutput(BaseModel):
    """Summarization agent output."""
    summary: str
    key_topics: List[str] = []
    confidence: float = Field(ge=0.0, le=1.0, default=0.0)


class PlanningOutput(BaseModel):
    """Planning agent output."""
    run_agents: List[str] = []
    skip_agents: List[str] = []
    rationale: str = ""


class TranscriptMetadata(BaseModel):
    """Metadata extracted from transcript."""
    title: Optional[str] = None
    date: Optional[str] = None
    participants: List[str] = []
    duration: Optional[str] = None


class AgentMetrics(BaseModel):
    """Observability metrics for an agent execution."""
    agent_name: str
    execution_time_ms: float = 0.0
    token_usage: int = 0
    confidence: float = 0.0
    error: Optional[str] = None


# --- Main Shared State ---

class TranscriptState(BaseModel):
    """
    Complete shared state for LangGraph orchestration.
    All agents read from and write to this state.
    """
    # Input
    raw_transcript: str = ""
    
    # Preprocessing outputs
    cleaned_transcript: str = ""
    transcript_chunks: List[str] = []
    metadata: Optional[TranscriptMetadata] = None
    
    # Planning outputs
    planning_output: Optional[PlanningOutput] = None
    
    # Execution agent outputs
    summary_output: Optional[SummaryOutput] = None
    decisions: List[Decision] = []
    action_items: List[ActionItem] = []
    assigned_actions: List[AssignedAction] = []
    emails: List[Email] = []
    
    # Quality & control
    validation_errors: List[str] = []
    retry_count: int = 0
    requires_human_review: bool = False
    human_review_reasons: List[str] = []
    
    # Observability
    metrics: List[AgentMetrics] = []
    execution_log: List[str] = []
    
    # Status
    status: str = "initialized"
    error: Optional[str] = None
    
    class Config:
        arbitrary_types_allowed = True


def merge_lists(left: List, right: List) -> List:
    """Reducer function to merge lists in state updates."""
    return left + right


# Type alias for state with reducers (for LangGraph)
def create_initial_state(transcript: str) -> TranscriptState:
    """Create initial state from raw transcript."""
    return TranscriptState(
        raw_transcript=transcript,
        status="initialized"
    )
