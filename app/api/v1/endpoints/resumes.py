from fastapi import APIRouter, UploadFile, File, Form, Body, HTTPException
from app.workers.pipeline import IngestionPipeline

router = APIRouter()
pipeline = IngestionPipeline()

@router.post("/ingest-batch")
async def ingest_batch_endpoint(
    files: list[UploadFile] = File(...),
    recruiter_id: str = Form(...)
):
    if not files:
        raise HTTPException(status_code=400, detail="Empty payload tracking.")
        
    prepared_files = []
    for file in files:
        content = await file.read()
        prepared_files.append((content, file.filename))
        
    report_summary = await pipeline.execute_batch(prepared_files, recruiter_id)
    return {"summary": report_summary}

@router.post("/match-jd")
async def match_job_description(
    jd_text: str = Body(..., embed=True), 
    limit: int = 5
):
    parsed_jd = await pipeline.parser.parse_jd_structured(jd_text)
    
    search_query = f"Title: {parsed_jd.target_title}. Skills: {', '.join(parsed_jd.core_skills)}. Experience: {parsed_jd.experience_context}"
    matched_candidates = await pipeline.search(query_text=search_query, limit=limit)
    
    return {
        "parsed_requirements": {
            "title": parsed_jd.target_title,
            "skills": parsed_jd.core_skills,
            "experience_context": parsed_jd.experience_context
        },
        "matches": matched_candidates
    }

@router.get("/search")
async def search_candidates_endpoint(query: str, limit: int = 5):
    results = await pipeline.search(query_text=query, limit=limit)
    return {"results": results}