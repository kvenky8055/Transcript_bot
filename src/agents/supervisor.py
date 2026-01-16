"""
Supervisor Agent - System Orchestrator.
Control Plane agent that manages workflow execution.
"""
from ..state import TranscriptState
from ..config import MAX_RETRIES
from .base import BaseAgent


class SupervisorAgent(BaseAgent):
    """
    Root orchestrator for the multi-agent system.
    
    Responsibilities:
    - Validate transcript readiness
    - Initialize global state
    - Handle failures and retries
    - Enforce schema correctness
    - Decide termination conditions
    """
    
    @property
    def name(self) -> str:
        return "SupervisorAgent"
    
    def _execute(self, state: TranscriptState) -> TranscriptState:
        """Validate input and prepare for execution."""
        
        # Validate transcript readiness
        if not state.raw_transcript or not state.raw_transcript.strip():
            state.error = "Empty transcript provided"
            state.status = "failed"
            return state
        
        # Check minimum length
        if len(state.raw_transcript.strip()) < 50:
            state.error = "Transcript too short (minimum 50 characters)"
            state.status = "failed"
            return state
        
        # Initialize state for processing
        state.status = "processing"
        state.validation_errors = []
        
        # Log initialization
        state.execution_log.append(
            f"[{self.name}] Initialized with transcript of {len(state.raw_transcript)} characters"
        )
        
        return state
    
    def should_retry(self, state: TranscriptState) -> bool:
        """Determine if retry is needed and allowed."""
        if state.retry_count >= MAX_RETRIES:
            return False
        
        # Retry if there are validation errors that can be fixed
        if state.validation_errors:
            return True
        
        return False
    
    def increment_retry(self, state: TranscriptState) -> TranscriptState:
        """Increment retry count."""
        state.retry_count += 1
        state.execution_log.append(
            f"[{self.name}] Retry attempt {state.retry_count}/{MAX_RETRIES}"
        )
        return state
