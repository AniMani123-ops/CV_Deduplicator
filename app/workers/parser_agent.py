from app.models.candidate import CandidateProfile

class JDBreakdown:
    def __init__(self, target_title: str, core_skills: list[str], experience_context: str):
        self.target_title = target_title
        self.core_skills = core_skills
        self.experience_context = experience_context

class ParserAgent:
    async def parse_cv_structured(self, text: str) -> CandidateProfile:
        # Added name="" to match your core model's required initializer parameters
        return CandidateProfile(name="", email="", current_title="", skills=[])

    async def parse_jd_structured(self, jd_text: str) -> JDBreakdown:
        return JDBreakdown(
            target_title="Data Analyst",
            core_skills=["Python", "SQL", "Tableau"],
            experience_context="2+ years corporate analytics environment"
        )