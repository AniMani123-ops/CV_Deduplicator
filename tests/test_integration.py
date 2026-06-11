import pytest
from unittest.mock import patch, AsyncMock
from httpx import AsyncClient, ASGITransport
from main import app

class MockProfile:
    def __init__(self, email, current_title, skills):
        self.email = email
        self.current_title = current_title
        self.skills = skills

class MockDelta:
    def __init__(self, is_updated=False):
        self.is_updated = is_updated

class MockDatabaseRecord:
    def __init__(self, id, recruiter_id, profile):
        self.id = id
        self.recruiter_id = recruiter_id
        self.profile = profile

@pytest.mark.asyncio
async def test_batch_ingestion_at_upper_limit():
    NUM_UNIQUE = 20
    NUM_DUPLICATES = 10
    TOTAL_FILES = NUM_UNIQUE + NUM_DUPLICATES

    with patch("app.utils.extractor.HybridExtractor.extract_text") as mock_extract, \
         patch("app.workers.parser_agent.ParserAgent.parse_cv_structured", new_callable=AsyncMock) as mock_parse, \
         patch("app.services.embedding.EmbeddingService.generate_embedding") as mock_embed, \
         patch("app.services.diff_engine.DiffEngine.compare_profiles") as mock_compare, \
         patch("app.repository.redis_repo.RedisRepository.acquire_lock") as mock_lock, \
         patch("app.repository.redis_repo.RedisRepository.release_lock") as mock_unlock, \
         patch("app.repository.postgres_repo.PostgresRepository.get_by_email", new_callable=AsyncMock) as mock_get_pg, \
         patch("app.repository.postgres_repo.PostgresRepository.create_candidate", new_callable=AsyncMock) as mock_create_pg:

        mock_extract.return_value = "Extracted Resume Work History Text Data"
        mock_embed.return_value = [0.1, 0.2, 0.3]
        mock_lock.return_value = True
        mock_unlock.return_value = True
        mock_compare.return_value = MockDelta(is_updated=False)

        mock_profiles = [
            MockProfile(
                email=f"candidate_{i}@example.com", 
                current_title=f"Software Engineer Level {i}", 
                skills=["Python", "FastAPI"]
            )
            for i in range(TOTAL_FILES)
        ]
        mock_parse.side_effect = mock_profiles

        pg_get_responses: list[MockDatabaseRecord | None] = [None] * NUM_UNIQUE
        
        for i in range(NUM_DUPLICATES):
            dup_index = NUM_UNIQUE + i
            pg_get_responses.append(
                MockDatabaseRecord(
                    id=f"mock-existing-id-{dup_index}", 
                    recruiter_id="Recruiter_Alpha", 
                    profile=mock_profiles[dup_index]
                )
            )
        mock_get_pg.side_effect = pg_get_responses

        mock_create_pg.side_effect = [f"mock-new-id-{i}" for i in range(NUM_UNIQUE)]

        multipart_files = []
        for i in range(TOTAL_FILES):
            filename = f"scaled_resume_candidate_{i}.pdf"
            multipart_files.append(("files", (filename, b"high_volume_stream_bytes", "application/pdf")))

        form_data = {
            "recruiter_id": "Recruiter_Alpha"
        }

        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(
                "/api/v1/resumes/ingest-batch",
                files=multipart_files,
                data=form_data
            )
            
            assert response.status_code == 200
            
            summary = response.json()["summary"]
            assert len(summary) == TOTAL_FILES
            
            for i in range(NUM_UNIQUE):
                assert summary[i]["status"] == "SUCCESS"
                assert summary[i]["candidate_id"] == f"mock-new-id-{i}"
            
            for i in range(NUM_UNIQUE, TOTAL_FILES):
                assert summary[i]["status"] == "REJECTED"
                assert summary[i]["status_code"] == 400
                assert "Duplicate Submission" in summary[i]["detail"]