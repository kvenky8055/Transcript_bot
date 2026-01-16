"""
Transcript Preprocessing Agent - Input Normalization.
Execution Plane agent with NO LLM usage.
"""
import re
from typing import List, Tuple
from ..state import TranscriptState, TranscriptMetadata
from .base import BaseAgent


class PreprocessingAgent(BaseAgent):
    """
    Deterministic preprocessing agent (no LLM).
    
    Responsibilities:
    - Clean timestamps
    - Normalize speaker names
    - Chunk transcript
    - Extract metadata (participants, date, meeting title)
    """
    
    @property
    def name(self) -> str:
        return "PreprocessingAgent"
    
    def _execute(self, state: TranscriptState) -> TranscriptState:
        """Clean and preprocess the transcript."""
        
        raw = state.raw_transcript
        
        # Extract metadata first
        state.metadata = self._extract_metadata(raw)
        
        # Clean the transcript
        cleaned = self._clean_timestamps(raw)
        cleaned = self._normalize_speakers(cleaned)
        state.cleaned_transcript = cleaned
        
        # Chunk for processing
        state.transcript_chunks = self._chunk_transcript(cleaned)
        
        state.execution_log.append(
            f"[{self.name}] Preprocessed: {len(state.transcript_chunks)} chunks, "
            f"{len(state.metadata.participants)} participants"
        )
        
        return state
    
    def _extract_metadata(self, text: str) -> TranscriptMetadata:
        """Extract meeting metadata from transcript."""
        
        # Extract title (look for patterns like [Meeting Title] or "Meeting: Title")
        title = None
        title_patterns = [
            r'\[([^\]]+)\]',  # [Meeting Title]
            r'Meeting:\s*(.+?)(?:\n|$)',  # Meeting: Title
            r'Subject:\s*(.+?)(?:\n|$)',  # Subject: Title
        ]
        for pattern in title_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                title = match.group(1).strip()
                break
        
        # Extract date (various formats)
        date = None
        date_patterns = [
            r'(\d{4}-\d{2}-\d{2})',  # 2024-01-15
            r'(\d{1,2}/\d{1,2}/\d{4})',  # 1/15/2024
            r'(January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2},?\s+\d{4}',
        ]
        for pattern in date_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                date = match.group(0).strip()
                break
        
        # Extract participants (speaker names)
        participants = self._extract_speakers(text)
        
        return TranscriptMetadata(
            title=title,
            date=date,
            participants=participants
        )
    
    def _extract_speakers(self, text: str) -> List[str]:
        """Extract unique speaker names from transcript."""
        # Common patterns: "Name:", "Name -", "[Name]"
        patterns = [
            r'^([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)\s*:',  # Name: or Full Name:
            r'^\[([A-Z][a-z]+(?:\s[A-Z][a-z]+)?)\]',  # [Name]
        ]
        
        speakers = set()
        for line in text.split('\n'):
            line = line.strip()
            for pattern in patterns:
                match = re.match(pattern, line)
                if match:
                    speaker = match.group(1).strip()
                    # Filter out common non-names
                    if speaker.lower() not in ['meeting', 'note', 'action', 'date', 'time', 'subject']:
                        speakers.add(speaker)
        
        return sorted(list(speakers))
    
    def _clean_timestamps(self, text: str) -> str:
        """Remove or normalize timestamps."""
        # Remove various timestamp formats
        patterns = [
            r'\[\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM)?\]',  # [10:30 AM]
            r'\(\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM)?\)',  # (10:30)
            r'^\d{1,2}:\d{2}(?::\d{2})?\s*(?:AM|PM)?\s*-?\s*',  # 10:30 - at line start
        ]
        
        cleaned = text
        for pattern in patterns:
            cleaned = re.sub(pattern, '', cleaned, flags=re.MULTILINE)
        
        return cleaned
    
    def _normalize_speakers(self, text: str) -> str:
        """Normalize speaker name formats."""
        # Standardize to "Name:" format
        # Convert [Name] to Name:
        text = re.sub(r'^\[([A-Za-z\s]+)\]', r'\1:', text, flags=re.MULTILINE)
        
        # Remove extra whitespace
        text = re.sub(r'\n\s*\n', '\n\n', text)
        text = re.sub(r'[ \t]+', ' ', text)
        
        return text.strip()
    
    def _chunk_transcript(self, text: str, chunk_size: int = 2000) -> List[str]:
        """Split transcript into processable chunks."""
        if len(text) <= chunk_size:
            return [text]
        
        chunks = []
        lines = text.split('\n')
        current_chunk = []
        current_size = 0
        
        for line in lines:
            line_size = len(line) + 1  # +1 for newline
            
            if current_size + line_size > chunk_size and current_chunk:
                chunks.append('\n'.join(current_chunk))
                current_chunk = [line]
                current_size = line_size
            else:
                current_chunk.append(line)
                current_size += line_size
        
        if current_chunk:
            chunks.append('\n'.join(current_chunk))
        
        return chunks
