from fastapi import FastAPI
from job_search import search_jobs
from resume_analyzer import extract_resume
from resume_analyzer import sanitize_resume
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
@app.get("/resume")
def get_resume():

    return {
        "resume_text": sanitize_resume(),
        "experience_level": "Fresher",
        "professional_experience_years": 0,
        "professional_experience_months": 0,
        "graduation_year": 2027,
        "currently_pursuing_degree": True,
        "country": "India",
        "max_job_age_minutes": 55
    }