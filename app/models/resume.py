from pydantic import BaseModel
from typing import List, Optional

class WorkExperience(BaseModel):
    company: str
    title: str
    start_date: str
    end_date: Optional[str] = None
    location: Optional[str] = None
    bullets: List[str]
    is_current: bool = False

class Education(BaseModel):
    institution: str
    degree: Optional[str] = "N/A"
    field: Optional[str] = "N/A"
    year: Optional[int] = None
    gpa: Optional[float] = None

class ResumeData(BaseModel):
    full_name: str
    email: str
    phone: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    portfolio: Optional[str] = None
    summary: Optional[str] = None
    experience: List[WorkExperience]
    skills: List[str]
    education: List[Education]
    certifications: List[str] = []
    languages: List[str] = []
    projects: List[str] = []
    raw_text: Optional[str] = None
