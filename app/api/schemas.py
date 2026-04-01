"""Request/Response schemas for the Resume AI API."""

from typing import Optional, Literal, Dict, Any, List
from pydantic import BaseModel


class GenerateRequest(BaseModel):
    """Request to modify an existing resume for a job description."""
    provider: str
    model: str
    api_key: str
    jd_text: str
    template: str = "classic"
    skill_name: Optional[str] = None
    skill_content: Optional[str] = None
    output_format: Literal["pdf", "docx"] = "pdf"
    preserve_formatting: bool = False
    # resume_file is sent as UploadFile, not in JSON body


class CreateRequest(BaseModel):
    """Request to create a resume from scratch."""
    provider: str
    model: str
    api_key: str
    jd_text: str
    template: str = "classic"
    skill_name: Optional[str] = None
    skill_content: Optional[str] = None
    output_format: Literal["pdf", "docx"] = "pdf"
    user_info: Dict[str, Any]


class ValidateKeyRequest(BaseModel):
    provider: str
    model: str
    api_key: str


class ValidateKeyResponse(BaseModel):
    valid: bool
    message: str


class DiffItem(BaseModel):
    section: str
    field: str
    original: str
    modified: str


class GenerateResponse(BaseModel):
    success: bool
    message: str
    filename: Optional[str] = None
    diffs: List[DiffItem] = []
    stats: Dict[str, Any] = {}
