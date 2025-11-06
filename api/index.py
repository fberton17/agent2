"""
Vercel serverless entry point.
This file is required for Vercel to properly route requests to FastAPI.
"""
from app.main import app

# Export the FastAPI app for Vercel
__all__ = ["app"]

