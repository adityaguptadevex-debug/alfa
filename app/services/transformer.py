"""Resume Transformer – orchestrates AI calls, enforces change budget, produces diffs."""

import json
import re
import copy
import os
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

from app.models.resume import ResumeData
from app.models.job import JobRequirements, ChangeBudget
from app.services.ai_client import AIClient
from app.prompts.skill_align import SKILL_SYSTEM_PROMPT, SKILL_USER_PROMPT
from app.prompts.experience_enhance import EXPERIENCE_SYSTEM_PROMPT, EXPERIENCE_USER_PROMPT
from app.prompts.summary_generate import SUMMARY_SYSTEM_PROMPT, SUMMARY_USER_PROMPT
from app.services.utils import parse_ai_json


@dataclass
class DiffEntry:
    section: str
    field: str
    original: str
    modified: str


@dataclass
class TransformResult:
    resume: ResumeData
    diffs: List[DiffEntry] = field(default_factory=list)
    stats: Dict[str, Any] = field(default_factory=dict)


def compute_change_budget(resume: ResumeData) -> ChangeBudget:
    """Compute the change budget based on the 90-percent rule."""
    total_bullets = sum(len(exp.bullets) for exp in resume.experience)
    max_rewrites = max(1, int(total_bullets * 0.9))
    max_skill_adds = 3
    return ChangeBudget(
        max_bullet_rewrites=max_rewrites,
        max_skill_additions=max_skill_adds,
        rewrite_summary=True,
    )





class ResumeTransformer:
    """Orchestrates the full resume transformation pipeline."""

    def __init__(self, ai_client: AIClient):
        self.ai = ai_client

    async def transform(
        self, resume: ResumeData, job: JobRequirements, skill_name: Optional[str] = None, skill_content: Optional[str] = None
    ) -> TransformResult:
        """Run the full transformation: skills → experience → summary."""
        final_skill_content = skill_content or self._load_skill(skill_name)
        budget = compute_change_budget(resume)
        working = resume.model_copy(deep=True)
        diffs: List[DiffEntry] = []
        stats: Dict[str, Any] = {}

        # ── Step 1: Skill alignment ──────────────────────────────────
        skill_result = await self._align_skills(working, job, budget, skill_content=final_skill_content)
        skills_added = skill_result.get("skills_to_add", [])[:budget.max_skill_additions]
        skills_emphasized = skill_result.get("skills_to_emphasize", [])

        for s in skills_added:
            if s not in working.skills:
                working.skills.append(s)
                diffs.append(DiffEntry("skills", "added", "", s))

        # Move emphasized skills to front
        for s in reversed(skills_emphasized):
            if s in working.skills:
                working.skills.remove(s)
                working.skills.insert(0, s)

        stats["skills_added"] = len(skills_added)
        stats["skills_emphasized"] = len(skills_emphasized)

        # ── Step 2: Experience enhancement ───────────────────────────
        exp_result = await self._enhance_experience(working, job, budget, skill_content=final_skill_content)
        modified_bullets = exp_result.get("modified_bullets", [])
        # Enforce budget
        modified_bullets = modified_bullets[:budget.max_bullet_rewrites]

        for mod in modified_bullets:
            ri = mod.get("role_index", 0)
            bi = mod.get("bullet_index", 0)
            if ri < len(working.experience) and bi < len(working.experience[ri].bullets):
                original = working.experience[ri].bullets[bi]
                new_text = mod.get("new_text", original)
                if new_text != original:
                    working.experience[ri].bullets[bi] = new_text
                    diffs.append(DiffEntry(
                        "experience",
                        f"role[{ri}].bullet[{bi}]",
                        original,
                        new_text,
                    ))

        stats["bullets_rewritten"] = len([d for d in diffs if d.section == "experience"])
        stats["total_bullets"] = sum(len(e.bullets) for e in resume.experience)

        # ── Step 3: Summary generation ───────────────────────────────
        if budget.rewrite_summary:
            new_summary = await self._generate_summary(working, job, skill_content=final_skill_content)
            old_summary = working.summary or ""
            if new_summary and new_summary != old_summary:
                working.summary = new_summary
                diffs.append(DiffEntry("summary", "summary", old_summary, new_summary))
                stats["summary_rewritten"] = True

        return TransformResult(resume=working, diffs=diffs, stats=stats)

    def _load_skill(self, skill_name: Optional[str]) -> str:
        """Load skill instructions from an .md file in app/skills/."""
        if not skill_name:
            return ""

        # Normalize skill name (e.g. "Professional" -> "professional")
        fname = skill_name.lower().strip() + ".md"
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        skill_path = os.path.join(base_dir, "skills", fname)

        if os.path.exists(skill_path):
            try:
                with open(skill_path, "r", encoding="utf-8") as f:
                    return f.read()
            except Exception:
                return ""
        return ""

    async def create_from_scratch(
        self, job: JobRequirements, user_info: dict, skill_name: Optional[str] = None, skill_content: Optional[str] = None
    ) -> ResumeData:
        """Create a resume from user-provided info and a job description."""
        final_skill_content = skill_content or self._load_skill(skill_name)
        prompt_system = f"""You are an expert resume writer. Given user information and a target job,
create a complete resume in JSON format matching this schema:

{{
  "full_name": "string",
  "email": "string",
  "phone": "string or null",
  "linkedin": "string or null",
  "github": "string or null",
  "portfolio": "string or null",
  "summary": "string",
  "experience": [{{"company":"string","title":"string","start_date":"string","end_date":"string or null","location":"string or null","bullets":["string"],"is_current":false}}],
  "skills": ["string"],
  "education": [{{"institution":"string","degree":"string","field":"string","year":null,"gpa":null}}],
  "certifications": ["string"],
  "languages": ["string"],
  "projects": ["string"]
}}

{final_skill_content}

Rules:
- Return ONLY valid JSON. No prose.
- Do NOT invent companies, degrees, titles, or metrics not in the user data.
- Tailor the summary and bullet wording toward the target job.
- Keep bullets factual and achievement-oriented."""

        prompt_user = f"""User information:
{json.dumps(user_info, indent=2)}

Target job requirements:
{json.dumps(job.model_dump(), indent=2)}"""

        response = await self.ai.complete(system=prompt_system, user=prompt_user)
        data = parse_ai_json(response)
        return ResumeData(**data)

    # ── Private helpers ──────────────────────────────────────────────

    async def _align_skills(
        self, resume: ResumeData, job: JobRequirements, budget: ChangeBudget, skill_content: str = ""
    ) -> dict:
        user_prompt = SKILL_USER_PROMPT.format(
            existing_skills_json=json.dumps(resume.skills),
            required_skills_json=json.dumps(job.required_skills),
            preferred_skills_json=json.dumps(job.preferred_skills),
        )
        sys_prompt = SKILL_SYSTEM_PROMPT
        if skill_content:
             sys_prompt += f"\n\n{skill_content}"
        
        response = await self.ai.complete(system=sys_prompt, user=user_prompt)
        return parse_ai_json(response)

    async def _enhance_experience(
        self, resume: ResumeData, job: JobRequirements, budget: ChangeBudget, skill_content: str = ""
    ) -> dict:
        experience_data = [exp.model_dump() for exp in resume.experience]
        sys_prompt = EXPERIENCE_SYSTEM_PROMPT.format(max_bullets=budget.max_bullet_rewrites)
        if skill_content:
            sys_prompt += f"\n\n{skill_content}"

        user_prompt = EXPERIENCE_USER_PROMPT.format(
            experience_json=json.dumps(experience_data, indent=2),
            keywords_list=json.dumps(job.keywords),
            tone=job.tone,
        )
        response = await self.ai.complete(system=sys_prompt, user=user_prompt)
        return parse_ai_json(response)

    async def _generate_summary(
        self, resume: ResumeData, job: JobRequirements, skill_content: str = ""
    ) -> str:
        profile = {
            "name": resume.full_name,
            "current_title": resume.experience[0].title if resume.experience else "Professional",
            "years_hint": len(resume.experience),
            "top_skills": resume.skills[:5],
        }
        top_reqs = job.required_skills[:3]
        user_prompt = SUMMARY_USER_PROMPT.format(
            profile_json=json.dumps(profile),
            role_title=job.role_title,
            tone=job.tone,
            top_3_requirements=json.dumps(top_reqs),
        )
        sys_prompt = SUMMARY_SYSTEM_PROMPT
        if skill_content:
            sys_prompt += f"\n\n{skill_content}"

        response = await self.ai.complete(system=sys_prompt, user=user_prompt)
        data = parse_ai_json(response)
        return data.get("summary", "")
