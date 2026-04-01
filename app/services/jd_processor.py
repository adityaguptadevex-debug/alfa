"""Job Description processor – parses raw JD text into JobRequirements via AI."""

from app.models.job import JobRequirements
from app.services.ai_client import AIClient
from app.services.utils import parse_ai_json


JD_SYSTEM_PROMPT = """You are an expert job-description analyst.
Given a raw job description, extract structured requirements into a JSON object matching this schema:

{
  "role_title": "string",
  "experience_level": "string (entry/mid/senior/lead/executive)",
  "required_skills": ["string"],
  "preferred_skills": ["string"],
  "keywords": ["string – ATS keywords found throughout the posting"],
  "tone": "string (formal/conversational/technical/startup-casual)",
  "responsibilities": ["string"],
  "company_values": ["string"]
}

Rules:
- Return ONLY valid JSON. START WITH '{' AND END WITH '}'. No prose, no markdown.
- keywords should be 10-20 ATS-relevant terms from the posting.
- Experience level should be inferred from years of experience or title.
- Tone should reflect the writing style of the posting."""


async def process_jd(jd_text: str, ai_client: AIClient) -> JobRequirements:
    """Parse a raw job description into structured JobRequirements."""
    if not jd_text.strip():
        raise ValueError("Job description text is empty.")

    response = await ai_client.complete(
        system=JD_SYSTEM_PROMPT,
        user=f"Job description:\n\n{jd_text}",
    )

    data = parse_ai_json(response)
    return JobRequirements(**data)
