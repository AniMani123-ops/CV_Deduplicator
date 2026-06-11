from .resumes import router as resumes_router

# Exposing it cleanly for the parent router
__all__ = ["resumes_router"]