from fastapi import FastAPI
from job_search import search_jobs

app = FastAPI()

@app.get("/")
def home():
    return {
        "message": "AI Job Agent is running",
        "status": "success"
    }

@app.get("/jobs")
def get_jobs():
    jobs = search_jobs()

    return {
        "total_jobs": len(jobs),
        "jobs": jobs
    }