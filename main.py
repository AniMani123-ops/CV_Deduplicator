from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import text

from app.repository.database import AsyncSessionLocal
from app.api.v1.endpoints import resumes

async def init_hybrid_search_schema():
    print("⏳ Running database schema migrations for Hybrid Search...")
    async with AsyncSessionLocal() as session:
        async with session.begin():
            await session.execute(text("""
                ALTER TABLE candidates ADD COLUMN IF NOT EXISTS searchable_text_tokens tsvector;
                
                CREATE OR REPLACE FUNCTION candidates_tsvector_trigger() RETURNS trigger AS $$
                begin
                  new.searchable_text_tokens :=
                    setweight(to_tsvector('english', coalesce(new.profile->>'current_title','')), 'A') ||
                    setweight(to_tsvector('english', coalesce(new.profile->>'skills','')), 'B') ||
                    setweight(to_tsvector('english', coalesce(new.raw_resume_text,'')), 'C');
                  return new;
                end
                $$ LANGUAGE plpgsql;

                DROP TRIGGER IF EXISTS tg_candidates_search_update ON candidates;
                
                CREATE TRIGGER tg_candidates_search_update BEFORE INSERT OR UPDATE
                ON candidates FOR EACH ROW EXECUTE FUNCTION candidates_tsvector_trigger();

                CREATE INDEX IF NOT EXISTS idx_candidates_search ON candidates USING gin(searchable_text_tokens);
            """))
    print("✅ Hybrid Search database schema is up to date!")

@asynccontextmanager
async def lifespan(app: FastAPI):
    try:
        await init_hybrid_search_schema()
    except Exception as e:
        print(f"❌ Migration Failed: {e}")
    yield

app = FastAPI(
    title="AI Recruitment Agent Sorter Framework",
    lifespan=lifespan
)

app.include_router(resumes.router, prefix="/api/v1/resumes")