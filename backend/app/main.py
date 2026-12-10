from fastapi import FastAPI

from app.core.database import Base, engine
from app.modules.academics import models
from app.modules.academics.routes import router as academics_router

app = FastAPI(
    title="The Last Knight's Battle",
    description="AI-powered exam preparation system",
    version="0.1.0"
)

if engine is not None:
    Base.metadata.create_all(bind=engine)

app.include_router(academics_router)
@app.get("/")
def home():
    return {
        "message": "Welcome to The Last Knight's Battle!",
        "status": "Backend is running"
    }