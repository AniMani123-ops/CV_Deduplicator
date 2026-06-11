# app/models/candidate.py
from pydantic import BaseModel, Field

class CandidateProfile(BaseModel):
    name: str = Field(description="Full name of the candidate")
    email: str = Field(description="Extracted primary contact email address")
    skills: list[str] = Field(default=[], description="Core technical tools, languages, or frameworks listed")
    certifications: list[str] = Field(default=[], description="Industry certs or professional credentials")
    current_title: str = Field(default="", description="The most recent job title")

class CandidateDBRecord(BaseModel):
    id: str
    file_hash: str
    profile: CandidateProfile
    embedding: list[float] | None = None
    recruiter_id: str 