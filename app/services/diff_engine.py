# app/services/diff_engine.py
from app.models.candidate import CandidateProfile
from app.models.resume_diff import ProfileDelta

class DiffEngine:
    def compare_profiles(self, old: CandidateProfile, new: CandidateProfile) -> ProfileDelta:
        # Standardize arrays for matching comparisons
        new_skills_clean = [s.strip().lower() for s in new.skills]
        old_skills_clean = [s.strip().lower() for s in old.skills]
        
        new_certs_clean = [c.strip().lower() for c in new.certifications]
        old_certs_clean = [c.strip().lower() for c in old.certifications]
        
        # 1. Isolate Added vs. Removed Skills
        added_skills = [s for s in new.skills if s.strip().lower() not in old_skills_clean]
        removed_skills = [s for s in old.skills if s.strip().lower() not in new_skills_clean]
        
        # 2. Isolate Added Certifications
        added_certs = [c for c in new.certifications if c.strip().lower() not in old_certs_clean]
        
        # 3. Analyze Title Changes & Promotions
        old_title_raw = getattr(old, "current_title", "").strip()
        new_title_raw = getattr(new, "current_title", "").strip()
        
        is_title_changed = old_title_raw.lower() != new_title_raw.lower() and bool(new_title_raw)
        is_promoted = False
        
        if is_title_changed:
            old_low = old_title_raw.lower()
            new_low = new_title_raw.lower()
            
            # Simple algorithmic heuristic checking for progressive rank advancements
            if "intern" in old_low and "intern" not in new_low:
                is_promoted = True
            elif "junior" in old_low and "junior" not in new_low:
                is_promoted = True
            elif any(kw in new_low for kw in ["senior", "lead", "manager", "principal", "head"]) and not any(kw in old_low for kw in ["senior", "lead", "manager", "principal", "head"]):
                is_promoted = True
            elif old_low == "" and new_low != "":
                is_promoted = True # Stepping from unlisted/student status to a formal industry title
        
        # Determine if any structural changes occurred overall
        is_updated = bool(added_skills or removed_skills or added_certs or is_title_changed)
        
        return ProfileDelta(
            is_updated=is_updated,
            new_skills=added_skills,
            removed_skills=removed_skills,
            new_certifications=added_certs,
            old_title=old_title_raw if is_title_changed else None,
            new_title=new_title_raw if is_title_changed else None,
            is_promoted=is_promoted
        )