import pytest
from app.workers.pipeline import IngestionPipeline
from app.services.diff_engine import DiffEngine

class DummyProfile:
    def __init__(self, email, current_title, skills, certifications=None):
        self.email = email
        self.current_title = current_title
        self.skills = skills
        self.certifications = certifications if certifications is not None else []

@pytest.fixture
def pipeline():
    return IngestionPipeline()

@pytest.fixture
def diff_engine():
    return DiffEngine()


# ==============================================================================
# PIPELINE UTILITY UNIT TESTS
# ==============================================================================

def test_optimize_text_payload_removes_duplicates_and_whitespace(pipeline):
    raw_text = "Python   Developer\nPython   Developer\n\n\nSkills: FastAPI"
    expected = "Python Developer\nSkills: FastAPI"
    assert pipeline._optimize_text_payload(raw_text) == expected

def test_optimize_text_payload_truncates_at_max_characters(pipeline):
    raw_text = "A" * 100
    assert len(pipeline._optimize_text_payload(raw_text, max_chars=50)) == 50

@pytest.mark.parametrize("input_email, expected_output", [
    ("test . user @ gmail . com", "test.user@gmail.com"),
    ("candidate_alpha [at] outlook.com", "candidate_alpha@outlook.com"),
    ("RECRUITMENT(at)company.org", "recruitment@company.org"),
    ("no_email_present_here", None),
])
def test_heal_and_extract_email_variants(pipeline, input_email, expected_output):
    assert pipeline._heal_and_extract_email(input_email) == expected_output

def test_segment_text_single_short_chunk(pipeline):
    text = "Short resume text block."
    chunks = pipeline._segment_text(text, chunk_size=100, overlap=10)
    assert chunks == [text]
    assert len(chunks) == 1

def test_segment_text_creates_overlapping_windows(pipeline):
    text = "A" * 3000
    chunk_size = 1500
    overlap = 200
    
    chunks = pipeline._segment_text(text, chunk_size=chunk_size, overlap=overlap)
    
    assert len(chunks) == 3
    assert len(chunks[0]) == 1500
    assert len(chunks[1]) == 1500
    assert len(chunks[2]) == 400


# ==============================================================================
# DIFF ENGINE UNIT TESTS
# ==============================================================================

def test_diff_engine_flags_identical_profiles_as_unchanged(diff_engine):
    old_profile = DummyProfile(
        email="anirvin@example.com",
        current_title="Data Analyst",
        skills=["Python", "SQL"]
    )
    new_profile = DummyProfile(
        email="anirvin@example.com",
        current_title="Data Analyst",
        skills=["Python", "SQL"]
    )
    
    delta = diff_engine.compare_profiles(old=old_profile, new=new_profile)
    assert delta.is_updated is False

def test_diff_engine_detects_title_evolution(diff_engine):
    old_profile = DummyProfile(
        email="anirvin@example.com",
        current_title="Junior Data Analyst",
        skills=["Python"]
    )
    new_profile = DummyProfile(
        email="anirvin@example.com",
        current_title="Senior Sports Analytics Engineer",
        skills=["Python"]
    )
    
    delta = diff_engine.compare_profiles(old=old_profile, new=new_profile)
    assert delta.is_updated is True

def test_diff_engine_detects_skills_expansion(diff_engine):
    old_profile = DummyProfile(
        email="anirvin@example.com",
        current_title="Developer",
        skills=["Python"]
    )
    new_profile = DummyProfile(
        email="anirvin@example.com",
        current_title="Developer",
        skills=["Python", "C++", "FastAPI"]
    )
    
    delta = diff_engine.compare_profiles(old=old_profile, new=new_profile)
    assert delta.is_updated is True

def test_diff_engine_ignores_skills_order_and_capitalization(diff_engine):
    old_profile = DummyProfile(
        email="anirvin@example.com",
        current_title="Developer",
        skills=["python", "C++"]
    )
    new_profile = DummyProfile(
        email="anirvin@example.com",
        current_title="Developer",
        skills=["C++", "Python"]
    )
    
    delta = diff_engine.compare_profiles(old=old_profile, new=new_profile)
    assert delta.is_updated is False