
from fastapi import FastAPI

# Create our application
app = FastAPI(
    title="The Last Knight's Battle",
    description="AI-powered JNTU R25 exam preparation system",
    version="0.1.0"
)

# First API endpoint
@app.get("/")
def home():
    return {
        "message": "Welcome to The Last Knight's Battle!",
        "status": "Backend is running"
    }
