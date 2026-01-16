"""
FastAPI application for the Notepad Transcript Automation System.
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.graph import process_transcript
from src.state import (
    TranscriptState,
    SummaryOutput,
    Decision,
    AssignedAction,
    Email,
)

app = FastAPI(
    title="Notepad Transcript Automation API",
    description="Multi-agent system for processing meeting transcripts",
    version="1.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class TranscriptInput(BaseModel):
    """Input model for transcript processing."""
    transcript: str


class ProcessingResult(BaseModel):
    """Output model for processing results."""
    status: str
    summary: Optional[SummaryOutput] = None
    decisions: List[Decision] = []
    assigned_actions: List[AssignedAction] = []
    emails: List[Email] = []
    requires_human_review: bool = False
    human_review_reasons: List[str] = []
    execution_log: List[str] = []
    error: Optional[str] = None


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Notepad Transcript Automation API",
        "version": "1.0.0",
        "endpoints": {
            "/process": "POST - Process a meeting transcript",
            "/health": "GET - Health check",
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


@app.post("/process", response_model=ProcessingResult)
async def process_meeting_transcript(input_data: TranscriptInput):
    """
    Process a meeting transcript through the multi-agent system.
    
    Returns:
        ProcessingResult with summary, decisions, action items, and emails
    """
    if not input_data.transcript or not input_data.transcript.strip():
        raise HTTPException(status_code=400, detail="Transcript cannot be empty")
    
    if len(input_data.transcript.strip()) < 50:
        raise HTTPException(
            status_code=400,
            detail="Transcript too short (minimum 50 characters)"
        )
    
    try:
        # Process through the workflow
        result = process_transcript(input_data.transcript)
        
        return ProcessingResult(
            status=result.status,
            summary=result.summary_output,
            decisions=result.decisions,
            assigned_actions=result.assigned_actions,
            emails=result.emails,
            requires_human_review=result.requires_human_review,
            human_review_reasons=result.human_review_reasons,
            execution_log=result.execution_log,
            error=result.error,
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Processing failed: {str(e)}"
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
