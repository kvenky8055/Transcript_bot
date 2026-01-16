"""
Base agent class for all agents in the system.
"""
from abc import ABC, abstractmethod
from typing import Dict, Any
import time
from ..state import TranscriptState, AgentMetrics


class BaseAgent(ABC):
    """
    Abstract base class for all agents.
    Provides common functionality for metrics and logging.
    """
    
    @property
    @abstractmethod
    def name(self) -> str:
        """Return the agent name."""
        pass
    
    @abstractmethod
    def _execute(self, state: TranscriptState) -> TranscriptState:
        """Execute the agent's core logic. Must be implemented by subclasses."""
        pass
    
    def run(self, state: TranscriptState) -> TranscriptState:
        """
        Run the agent with metrics collection.
        Wraps _execute with timing and error handling.
        """
        start_time = time.time()
        error = None
        confidence = 0.0
        
        try:
            # Add execution log entry
            state.execution_log.append(f"[{self.name}] Starting execution")
            
            # Execute agent logic
            state = self._execute(state)
            
            # Extract confidence if available
            confidence = self._get_confidence(state)
            
            state.execution_log.append(f"[{self.name}] Completed successfully")
            
        except Exception as e:
            error = str(e)
            state.execution_log.append(f"[{self.name}] Failed: {error}")
            state.error = error
            
        finally:
            # Record metrics
            execution_time = (time.time() - start_time) * 1000
            metrics = AgentMetrics(
                agent_name=self.name,
                execution_time_ms=execution_time,
                confidence=confidence,
                error=error
            )
            state.metrics.append(metrics)
        
        return state
    
    def _get_confidence(self, state: TranscriptState) -> float:
        """Extract confidence score from state based on agent type."""
        # Override in subclasses for specific confidence extraction
        return 0.0
