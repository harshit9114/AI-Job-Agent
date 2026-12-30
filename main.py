from application_detector import detect_application
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from job_search import search_jobs
from resume_analyzer import sanitize_resume
from pathlib import Path
import hashlib
import json


app = FastAPI()

CACHE_FILE = Path(__file__).parent / "search_profile.json"


class SearchProfile(BaseModel):

    resume_hash: str
    search_queries: list[str]


class ApplicationDetectionRequest(BaseModel):

    id: str
    title: str | None = None
    company: str | None = None
    site: str
    job_url: str
    job_url_direct: str | None = None
    verified_job_url: str
    posted_at: str
    is_test: bool


def get_resume_hash(resume_text):

    return hashlib.sha256(
        resume_text.encode("utf-8")
    ).hexdigest()


def load_search_profile():

    if not CACHE_FILE.exists():
        return {}

    try:

        profile = json.loads(
            CACHE_FILE.read_text(encoding="utf-8")
        )

        return profile if isinstance(profile, dict) else {}

    except (ValueError, OSError):
        return {}


@app.get("/")
def home():

    return {
        "message": "AI Job Agent is running",
        "status": "success"
    }


@app.get("/resume")
def get_resume():

    resume_text = sanitize_resume()

    resume_hash = get_resume_hash(resume_text)

    profile = load_search_profile()

    profile_valid = (
        profile.get("resume_hash") == resume_hash
        and isinstance(profile.get("search_queries"), list)
        and bool(profile.get("search_queries"))
    )

    return {
        "resume_text": resume_text,
        "resume_hash": resume_hash,
        "experience_level": "Fresher",
        "professional_experience_years": 0,
        "professional_experience_months": 0,
        "graduation_year": 2027,
        "currently_pursuing_degree": True,
        "country": "India",
        "max_job_age_minutes": 55,
        "profile_needs_refresh": not profile_valid,
        "search_queries": (
            profile["search_queries"]
            if profile_valid else []
        )
    }


@app.post("/search-profile")
def save_search_profile(profile: SearchProfile):

    current_hash = get_resume_hash(
        sanitize_resume()
    )

    if profile.resume_hash != current_hash:

        raise HTTPException(
            status_code=409,
            detail="Resume changed. Generate new queries."
        )

    queries = list(dict.fromkeys(
        query.strip()
        for query in profile.search_queries
        if query.strip()
    ))

    if not queries:

        raise HTTPException(
            status_code=400,
            detail="Provide at least one search query."
        )

    if any(len(query) > 120 for query in queries):

        raise HTTPException(
            status_code=400,
            detail="Search query is too long."
        )

    data = {
        "resume_hash": current_hash,
        "search_queries": queries
    }

    temporary_file = CACHE_FILE.with_suffix(".tmp")

    temporary_file.write_text(
        json.dumps(data, indent=4),
        encoding="utf-8"
    )

    temporary_file.replace(CACHE_FILE)

    return {
        "status": "success",
        "search_queries": queries
    }


@app.get("/jobs")
def get_jobs():

    profile = load_search_profile()

    current_hash = get_resume_hash(
        sanitize_resume()
    )

    queries = profile.get("search_queries")

    if (
        profile.get("resume_hash") != current_hash
        or not isinstance(queries, list)
        or not queries
        or not all(
            isinstance(q, str) and q.strip()
            for q in queries
        )
    ):

        raise HTTPException(
            status_code=409,
            detail=(
                "Search profile missing or outdated. "
                "Run n8n to generate queries."
            )
        )

    print("\nUsing resume-based search queries:")

    for query in queries:
        print("-", query)

    jobs = search_jobs(queries)

    return {
        "search_queries": queries,
        "total_jobs": len(jobs),
        "jobs": jobs
    }


@app.post("/detect-application")
def detect_job_application(
    job: ApplicationDetectionRequest
):

    return detect_application(
        job.model_dump()
    )