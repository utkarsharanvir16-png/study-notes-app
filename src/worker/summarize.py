import os
from google import genai
from pydantic import BaseModel, Field


class Flashcard(BaseModel):
    q: str = Field(description="Concise study question")
    a: str = Field(description="Clear, accurate answer")


class StudyNotes(BaseModel):
    title: str
    takeaways: list[str] = Field(min_length=3, max_length=7)
    flashcards: list[Flashcard] = Field(min_length=5, max_length=5)


def generate_study_notes(source_type: str, fallback_title: str, text: str) -> dict:
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("LLM_API_KEY")
    if not api_key:
        raise RuntimeError("Missing GEMINI_API_KEY environment variable")

    model = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
    client = genai.Client(api_key=api_key)

    prompt = (
        f"Source type: {source_type}\n"
        f"Fallback title: {fallback_title}\n"
        "Create concise study notes with key takeaways and EXACTLY 5 flashcards.\n\n"
        f"Content:\n{text}"
    )

    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": StudyNotes,
        },
    )

    parsed = StudyNotes.model_validate_json(response.text)
    return {
        "title": parsed.title or fallback_title,
        "takeaways": parsed.takeaways,
        "flashcards": [fc.model_dump() for fc in parsed.flashcards],
    }
