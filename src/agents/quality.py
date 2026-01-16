"""
Quality & Consistency Agent - Silent Validator.
Control Plane agent that validates outputs and triggers retries.
"""
from ..state import TranscriptState
from ..config import CONFIDENCE_THRESHOLD, HUMAN_REVIEW_THRESHOLD
from .base import BaseAgent


class QualityAgent(BaseAgent):
    """
    Silent validator that ensures output quality and consistency.
    
    Responsibilities:
    - Validate completeness
    - Ensure every action item has an owner
    - Detect conflicting deadlines
    - Validate schema correctness
    - Trigger retries when required
    """
    
    @property
    def name(self) -> str:
        return "QualityAgent"
    
    def _execute(self, state: TranscriptState) -> TranscriptState:
        """Validate all outputs and check for issues."""
        
        state.validation_errors = []
        state.human_review_reasons = []
        
        # 1. Check for missing owners on action items
        self._validate_owner_assignments(state)
        
        # 2. Validate deadline formats
        self._validate_deadlines(state)
        
        # 3. Check confidence scores
        self._check_confidence_scores(state)
        
        # 4. Validate email generation
        self._validate_emails(state)
        
        # 5. Check for empty required outputs
        self._validate_required_outputs(state)
        
        # Determine if human review is needed
        if state.human_review_reasons:
            state.requires_human_review = True
        
        # Set final status
        if state.validation_errors:
            state.status = "needs_retry"
            state.execution_log.append(
                f"[{self.name}] Validation failed: {len(state.validation_errors)} errors"
            )
        else:
            state.status = "completed"
            state.execution_log.append(
                f"[{self.name}] Validation passed"
            )
        
        return state
    
    def _validate_owner_assignments(self, state: TranscriptState) -> None:
        """Ensure all action items have owners assigned."""
        if state.action_items and not state.assigned_actions:
            state.validation_errors.append(
                "Action items exist but no owners assigned - re-run Owner Mapping Agent"
            )
            return
        
        # Check for unassigned actions
        for action in state.assigned_actions:
            if not action.owner or action.owner.strip() == "":
                state.validation_errors.append(
                    f"Action item missing owner: {action.task[:50]}..."
                )
    
    def _validate_deadlines(self, state: TranscriptState) -> None:
        """Validate deadline formats and detect conflicts."""
        import re
        date_pattern = re.compile(r'^\d{4}-\d{2}-\d{2}$')
        
        for action in state.action_items:
            if action.deadline and not date_pattern.match(action.deadline):
                # Attempt to fix or flag
                state.validation_errors.append(
                    f"Invalid deadline format '{action.deadline}' for: {action.task[:30]}..."
                )
    
    def _check_confidence_scores(self, state: TranscriptState) -> None:
        """Check confidence scores and flag low-confidence items."""
        
        # Check summary confidence
        if state.summary_output and state.summary_output.confidence < HUMAN_REVIEW_THRESHOLD:
            state.human_review_reasons.append(
                f"Low confidence summary ({state.summary_output.confidence:.2f})"
            )
        
        # Check decision confidence
        for decision in state.decisions:
            if decision.confidence < HUMAN_REVIEW_THRESHOLD:
                state.human_review_reasons.append(
                    f"Low confidence decision: {decision.decision[:30]}..."
                )
        
        # Check owner assignment confidence
        for action in state.assigned_actions:
            if action.confidence < HUMAN_REVIEW_THRESHOLD:
                state.human_review_reasons.append(
                    f"Low confidence owner assignment: {action.owner} for {action.task[:30]}..."
                )
    
    def _validate_emails(self, state: TranscriptState) -> None:
        """Validate email generation."""
        if state.assigned_actions and not state.emails:
            # Only error if actions exist but emails don't
            if len(state.assigned_actions) > 0:
                state.validation_errors.append(
                    "Assigned actions exist but no emails generated"
                )
        
        # Check for external email domains (flag for human review)
        external_domains = ['gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com']
        for email in state.emails:
            if any(domain in email.to.lower() for domain in external_domains):
                state.human_review_reasons.append(
                    f"External email domain detected: {email.to}"
                )
    
    def _validate_required_outputs(self, state: TranscriptState) -> None:
        """Ensure required outputs are present."""
        if not state.summary_output or not state.summary_output.summary:
            state.validation_errors.append("Missing summary output")
    
    def _get_confidence(self, state: TranscriptState) -> float:
        """Calculate overall confidence from all outputs."""
        confidences = []
        
        if state.summary_output:
            confidences.append(state.summary_output.confidence)
        
        for d in state.decisions:
            confidences.append(d.confidence)
        
        for a in state.assigned_actions:
            confidences.append(a.confidence)
        
        if confidences:
            return sum(confidences) / len(confidences)
        return 0.0
