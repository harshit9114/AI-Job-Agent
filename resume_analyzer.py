import re
from pathlib import Path
from pypdf import PdfReader


RESUME_PATH = Path(__file__).parent / "resume.pdf"


def extract_resume():

    if not RESUME_PATH.exists():
        raise FileNotFoundError("Resume PDF not found.")

    reader = PdfReader(RESUME_PATH)

    resume_text = "\n".join(
        page.extract_text() or ""
        for page in reader.pages
    ).strip()

    if not resume_text:
        raise ValueError("Unable to extract resume text.")

    return resume_text


def sanitize_resume():

    resume = extract_resume()

    education = re.search(
        r"\bEDUCATION\b",
        resume,
        re.IGNORECASE
    )

    if not education:
        raise ValueError("Education section not found.")

    resume = resume[education.start():]

    resume = re.sub(
        r"[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}",
        "",
        resume
    )

    resume = re.sub(
        r"(?:\+91[\s-]?)?[6-9]\d{9}\b",
        "",
        resume
    )

    resume = re.sub(
        r"https?://\S+",
        "",
        resume
    )

    return resume.strip()


if __name__ == "__main__":

    resume = sanitize_resume()

    print(resume)

    print("\nResume processed successfully.")