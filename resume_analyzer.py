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


if __name__ == "__main__":

    resume = extract_resume()

    print("Resume extracted successfully.")
    print("Total characters:", len(resume))