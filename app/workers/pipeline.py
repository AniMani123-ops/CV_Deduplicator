import re
from fastapi import HTTPException
from app.utils.extractor import HybridExtractor
from app.repository.redis_repo import RedisRepository
from app.repository.postgres_repo import PostgresRepository
from app.workers.parser_agent import ParserAgent
from app.services.diff_engine import DiffEngine
from app.services.embedding import EmbeddingService

class IngestionPipeline:
    def __init__(self):
        self.extractor = HybridExtractor()
        self.redis = RedisRepository()
        self.pg = PostgresRepository()
        self.parser = ParserAgent()
        self.diff_engine = DiffEngine()
        self.embedder = EmbeddingService()

    def _heal_and_extract_email(self, raw_text: str) -> str | None:
        if not raw_text:
            return None
            
        cleaned_text = re.sub(r'\s*(?:\[at\]|区域at区域|\(at\))\s*', '@', raw_text, flags=re.IGNORECASE)
        cleaned_text = re.sub(r'\s*@\s*', '@', cleaned_text)
        cleaned_text = re.sub(r'\s*\.\s*', '.', cleaned_text)
        
        email_match = re.search(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}', cleaned_text)
        if email_match:
            return email_match.group(0).lower().strip()
            
        return None

    def _optimize_text_payload(self, text: str, max_chars: int = 25000) -> str:
        if not text:
            return ""
        text = re.sub(r' +', ' ', text)
        text = re.sub(r'\n+', '\n', text)
        seen = set()
        clean_lines = []
        for line in text.split('\n'):
            normalized = line.strip().lower()
            if normalized and normalized not in seen:
                seen.add(normalized)
                clean_lines.append(line.strip())
        return "\n".join(clean_lines)[:max_chars]

    def _segment_text(self, text: str, chunk_size: int = 1500, overlap: int = 200) -> list[str]:
        chunks = []
        start = 0
        text_len = len(text)
        if text_len <= chunk_size:
            return [text] if text else [""]
            
        while start < text_len:
            end = start + chunk_size
            chunks.append(text[start:end])
            start += (chunk_size - overlap)
            if start >= text_len or end >= text_len:
                break
        return chunks

    async def execute(self, file_bytes: bytes, filename: str, recruiter_id: str):
        raw_text = self.extractor.extract_text(file_bytes, filename)
        if not raw_text:
            raise HTTPException(status_code=400, detail="Document processing failed: Unreadable content.")

        optimized_text = self._optimize_text_payload(raw_text)

        parsed_profile = await self.parser.parse_cv_structured(optimized_text)
        candidate_email = parsed_profile.email

        if not candidate_email or "@" not in candidate_email:
            healed_email = self._heal_and_extract_email(optimized_text)
            if healed_email:
                parsed_profile.email = healed_email
                candidate_email = healed_email

        if not candidate_email:
            raise HTTPException(
                status_code=422, 
                detail="Validation failure: Extraction engine missed the email identifier due to text degradation."
            )

        context_str = f"Title: {parsed_profile.current_title}. Skills: {', '.join(parsed_profile.skills)}. Experience: {optimized_text}"
        text_chunks = self._segment_text(context_str)
        
        chunk_embeddings = [self.embedder.generate_embedding(chunk) for chunk in text_chunks]
        vector = [sum(dimensions) / len(dimensions) for dimensions in zip(*chunk_embeddings)]

        is_lock_acquired = self.redis.acquire_lock(lock_key=candidate_email, owner_id=recruiter_id, ttl=900)
        if not is_lock_acquired:
            raise HTTPException(status_code=423, detail="Resource Concurrency Conflict: Ingestion active.")

        try:
            existing_record = await self.pg.get_by_email(candidate_email)
            
            if existing_record:
                if existing_record.recruiter_id != recruiter_id:
                    raise HTTPException(
                        status_code=409,
                        detail=f"Collision Rejection: This candidate's resume has already been submitted and claimed by '{existing_record.recruiter_id}'."
                    )
                
                delta = self.diff_engine.compare_profiles(old=existing_record.profile, new=parsed_profile)
                
                if not delta.is_updated:
                    raise HTTPException(
                        status_code=400,
                        detail="Duplicate Submission: You have already uploaded this exact resume version to your candidate database."
                    )
                
                await self.pg.update_profile(candidate_id=existing_record.id, updated_profile=parsed_profile, embedding=vector)
                return {
                    "status": "updated",
                    "message": "Profile evolution captured. Incremental changes applied to your candidate record.",
                    "candidate_id": existing_record.id,
                    "detected_changes": delta
                }
            
            new_id = await self.pg.create_candidate(profile=parsed_profile, embedding=vector, recruiter_id=recruiter_id)
            return {
                "status": "created",
                "message": "Candidate profile successfully ingested.",
                "candidate_id": new_id,
                "detected_changes": None
            }

        finally:
            self.redis.release_lock(lock_key=candidate_email, owner_id=recruiter_id)

    async def execute_batch(self, files: list[tuple[bytes, str]], recruiter_id: str) -> list[dict]:
        batch_report = []
        for file_bytes, filename in files:
            try:
                response = await self.execute(file_bytes, filename, recruiter_id)
                batch_report.append({
                    "filename": filename,
                    "status": "SUCCESS",
                    "detail": response["message"],
                    "candidate_id": response["candidate_id"]
                })
            except HTTPException as e:
                batch_report.append({
                    "filename": filename,
                    "status": "REJECTED",
                    "detail": e.detail,
                    "status_code": e.status_code
                })
            except Exception as e:
                batch_report.append({
                    "filename": filename,
                    "status": "FAILED",
                    "detail": f"Unexpected system disruption: {str(e)}"
                })
        return batch_report

    async def search(self, query_text: str, limit: int = 5) -> list[dict]:
        query_vector = self.embedder.generate_embedding(query_text)
        return await self.pg.hybrid_search(query_text=query_text, query_vector=query_vector, limit=limit)