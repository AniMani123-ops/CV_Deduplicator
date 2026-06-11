from pydantic import BaseModel

class ProfileDelta(BaseModel):
    is_updated: bool
    new_skills: list[str]
    removed_skills: list[str]
    new_certifications: list[str]
    old_title: str | None = None
    new_title: str | None = None
    is_promoted: bool = False


class UploadResponse(BaseModel):
    status: str
    message: str
    candidate_id: str
    detected_changes: ProfileDelta | None = None