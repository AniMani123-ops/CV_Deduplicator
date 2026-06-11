# app/api/v1/router.py
from fastapi import APIRouter
from app.api.v1.endpoints.resumes import router as resumes_router

api_router = APIRouter()

# This prefix "/resumes" adds the extra layer to your URL path
api_router.include_router(resumes_router, prefix="/resumes", tags=["resumes"])