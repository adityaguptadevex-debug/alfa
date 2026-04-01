from pydantic import BaseModel
from typing import List

class JobRequirements(BaseModel):
    role_title: str
    experience_level: str
    required_skills: List[str]
    preferred_skills: List[str]
    keywords: List[str]
    tone: str
    responsibilities: List[str]
    company_values: List[str] = []

class ChangeBudget(BaseModel):
    max_bullet_rewrites: int
    max_skill_additions: int
    rewrite_summary: bool = True
    max_title_tweaks: int = 0
    max_date_changes: int = 0
