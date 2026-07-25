EXPERIENCE_SYSTEM_PROMPT = """You are an expert resume strategist.
Rewrite bullet points to strongly align with the job description and keywords.
Improve any and all bullets across roles that benefit from optimization.
Preserve all facts, companies, dates, and titles exactly as given.
Mirror language from the job description where authentic.
Do NOT invent metrics, percentages, or achievements not in the original.
Output ONLY the JSON object, starting with '{' and ending with '}'. No prose, no markdown blocks.

Inventing credentials, companies, degrees, titles, dates, or metrics that
are not present in the source data is strictly prohibited. If you cannot
improve a bullet authentically, return it unchanged."""

EXPERIENCE_USER_PROMPT = """Work experience: {experience_json}
Job keywords to mirror: {keywords_list}
Tone: {tone}

IMPORTANT: YOU MUST return a single JSON object. DO NOT omit the outer curly braces.
Correct format:
{{
  "modified_bullets": [
    {{
      "role_index": 0,
      "bullet_index": 2,
      "original_text": "...",
      "new_text": "..."
    }}
  ]
}}"""
