import re
from urllib.parse import parse_qs, urlparse
import requests
from bs4 import BeautifulSoup
from youtube_transcript_api import YouTubeTranscriptApi


def extract_youtube_id(url: str) -> str | None:
    parsed = urlparse(url)
    host = (parsed.netloc or "").lower()
    if "youtu.be" in host:
        vid = parsed.path.lstrip("/").split("/")[0]
        return vid or None
    if "youtube.com" in host:
        qs = parse_qs(parsed.query)
        if "v" in qs and qs["v"]:
            return qs["v"][0]
        parts = [p for p in parsed.path.split("/") if p]
        if len(parts) >= 2 and parts[0] in ("shorts", "embed", "v"):
            return parts[1]
    return None


def fetch_source_text(url: str, max_chars: int = 12000) -> tuple[str, str, str]:
    video_id = extract_youtube_id(url)
    if video_id:
        ytt = YouTubeTranscriptApi()
        fetched = ytt.fetch(video_id, languages=["en"])
        lines = [getattr(item, "text", item.get("text", "")) for item in fetched]
        text = re.sub(r"\s+", " ", " ".join(lines)).strip()
        if not text:
            raise ValueError("Empty YouTube transcript")
        return "youtube", f"YouTube Video ({video_id})", text[:max_chars]

    resp = requests.get(
        url,
        timeout=15,
        headers={"User-Agent": "Mozilla/5.0 StudyNotesBot/1.0"},
    )
    resp.raise_for_status()

    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "aside", "noscript"]):
        tag.decompose()

    title = (soup.title.string or "Article").strip() if soup.title and soup.title.string else "Article"
    container = soup.find("article") or soup.find("main") or soup.body or soup
    paragraphs = [p.get_text(" ", strip=True) for p in container.find_all(["p", "h1", "h2", "h3", "li"])]
    text = re.sub(r"\s+", " ", "\n".join(p for p in paragraphs if p)).strip()
    if not text:
        raise ValueError("Could not extract article text")
    return "article", title[:200], text[:max_chars]
