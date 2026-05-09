"""
models.py
---------
Pydantic models for:
  - SHL Assessment catalog items
  - API request / response schemas
  - Internal agent state
"""

from typing import List, Optional
from pydantic import BaseModel, Field


# ─────────────────────────────────────────────
# Catalog Models
# ─────────────────────────────────────────────

class Assessment(BaseModel):
    """Represents a single SHL Individual Test Solution."""
    name: str
    url: str
    test_type: str                       # A=Ability, P=Personality, K=Knowledge, S=Simulation
    skills: List[str]
    description: str
    level: str = "entry"                 # 🔥 normalized default
    job_levels: List[str] = []
    duration_minutes: Optional[int] = None
    remote_testing: bool = True
    adaptive: bool = False


# ─────────────────────────────────────────────
# API Request / Response Models
# ─────────────────────────────────────────────

class Message(BaseModel):
    """A single message in the conversation history."""
    role: str = Field(..., pattern="^(user|assistant)$")
    content: str


class ChatRequest(BaseModel):
    """
    POST /chat request body.
    Contains the full conversation history (user + assistant turns).
    """
    messages: List[Message] = Field(
        ...,
        min_length=1,
        description="Full conversation history including the latest user message."
    )


class RecommendationItem(BaseModel):
    """A single recommended SHL assessment in the API response."""
    name: str
    url: str
    test_type: str


class ChatResponse(BaseModel):
    """
    POST /chat response body.
    STRICT schema — never deviate.
    """
    reply: str
    recommendations: List[RecommendationItem] = Field(default_factory=list)
    end_of_conversation: bool = False


# ─────────────────────────────────────────────
# Internal Agent Context (for future refinement)
# ─────────────────────────────────────────────

class CandidateContext(BaseModel):
    """
    Structured context extracted from the conversation.
    """
    role: Optional[str] = None
    experience_level: Optional[str] = None
    skills_required: List[str] = Field(default_factory=list)
    test_types_preferred: List[str] = Field(default_factory=list)
    industry: Optional[str] = None
    additional_notes: Optional[str] = None