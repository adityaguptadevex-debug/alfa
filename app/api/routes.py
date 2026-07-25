"""FastAPI route definitions for Resume AI."""

import json
import base64
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import JSONResponse, StreamingResponse

from app.api.schemas import (
    CreateRequest,
    ValidateKeyRequest,
    ValidateKeyResponse,
    DiffItem,
    GenerateResponse,
)
from app.services.ai_client import AIClient, UnsupportedProviderError
from app.services.pdf_parser import parse_resume
from app.services.jd_processor import process_jd
from app.services.transformer import ResumeTransformer
from app.services.exporter import ResumeExporter

router = APIRouter(prefix="/api", tags=["resume"])


@router.post("/validate-key", response_model=ValidateKeyResponse)
async def validate_key(req: ValidateKeyRequest):
    """Validate an AI provider API key with a minimal request."""
    try:
        client = AIClient(provider=req.provider, model=req.model, api_key=req.api_key)
        response = await client.complete(
            system="You are a test assistant.",
            user="Respond with exactly: OK",
        )
        return ValidateKeyResponse(valid=True, message="API key is valid.")
    except UnsupportedProviderError as e:
        return ValidateKeyResponse(valid=False, message=str(e))
    except Exception as e:
        return ValidateKeyResponse(valid=False, message=f"Invalid key: {str(e)[:200]}")


@router.post("/generate", response_model=GenerateResponse)
async def generate_resume(
    resume_file: UploadFile = File(...),
    provider: str = Form(...),
    model: str = Form(...),
    api_key: str = Form(...),
    jd_text: str = Form(...),
    template: str = Form("classic"),
    skill_name: str = Form(None),
    skill_file: UploadFile = File(None),
    output_format: str = Form("pdf"),
    preserve_formatting: bool = Form(False),
):
    """Modify an existing resume to match a job description."""
    try:
        ai = AIClient(provider=provider, model=model, api_key=api_key)

        # 1. Parse the uploaded resume
        file_bytes = await resume_file.read()
        resume_data = await parse_resume(file_bytes, resume_file.filename, ai)

        # 2. Process the job description
        job_requirements = await process_jd(jd_text, ai)

        # 2a. Handle optional skill file
        skill_content = None
        if skill_file:
            skill_bytes = await skill_file.read()
            skill_content = skill_bytes.decode("utf-8")

        # 3. Transform the resume
        transformer = ResumeTransformer(ai)
        result = await transformer.transform(
            resume_data, job_requirements, skill_name=skill_name, skill_content=skill_content
        )

        # 4. Export
        input_ext = resume_file.filename.rsplit(".", 1)[-1].lower() if "." in resume_file.filename else ""
        if preserve_formatting and input_ext == "docx" and output_format == "docx":
            file_data, filename = ResumeExporter.export_docx_with_preserved_formatting(
                original_docx=file_bytes,
                original_resume=resume_data,
                modified_resume=result.resume,
                diffs=result.diffs,
            )
        else:
            file_data, filename = ResumeExporter.export(
                result.resume, format=output_format, template_name=template,
                skill_content=skill_content,
            )

        # Encode file as base64 for JSON transport
        file_b64 = base64.b64encode(file_data).decode("utf-8")

        diffs = [
            DiffItem(
                section=d.section,
                field=d.field,
                original=d.original,
                modified=d.modified,
            )
            for d in result.diffs
        ]

        return GenerateResponse(
            success=True,
            message=f"Resume generated successfully ({len(diffs)} changes).",
            filename=filename,
            diffs=diffs,
            stats={**result.stats, "file_b64": file_b64},
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)[:300]}")


@router.post("/create", response_model=GenerateResponse)
async def create_resume(req: CreateRequest):
    """Create a new resume from scratch based on user info and a job description."""
    try:
        ai = AIClient(provider=req.provider, model=req.model, api_key=req.api_key)

        # 1. Process JD
        job_requirements = await process_jd(req.jd_text, ai)

        # 2. Create from scratch
        transformer = ResumeTransformer(ai)
        resume_data = await transformer.create_from_scratch(
            job_requirements, req.user_info, skill_name=req.skill_name, skill_content=req.skill_content
        )

        # 3. Export
        file_data, filename = ResumeExporter.export(
            resume_data, format=req.output_format, template_name=req.template,
            skill_content=req.skill_content,
        )
        file_b64 = base64.b64encode(file_data).decode("utf-8")

        return GenerateResponse(
            success=True,
            message="Resume created successfully from scratch.",
            filename=filename,
            diffs=[],
            stats={"file_b64": file_b64},
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)[:300]}")


@router.post("/pdf")
async def generate_pdf_direct(
    resume_file: UploadFile = File(...),
    provider: str = Form(...),
    model: str = Form(...),
    api_key: str = Form(...),
    jd_text: str = Form(...),
    template: str = Form("classic"),
    skill_name: str = Form(None),
    skill_file: UploadFile = File(None),
):
    """Generate a PDF resume directly, returning a binary PDF download."""
    try:
        ai = AIClient(provider=provider, model=model, api_key=api_key)

        file_bytes = await resume_file.read()
        resume_data = await parse_resume(file_bytes, resume_file.filename, ai)
        job_requirements = await process_jd(jd_text, ai)

        skill_content = None
        if skill_file:
            skill_content = (await skill_file.read()).decode("utf-8")

        transformer = ResumeTransformer(ai)
        result = await transformer.transform(
            resume_data, job_requirements, skill_name=skill_name, skill_content=skill_content
        )

        # Force PDF export
        pdf_bytes, filename = ResumeExporter.export(
            result.resume, format="pdf", template_name=template
        )

        return StreamingResponse(
            iter([pdf_bytes]),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'},
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error: {str(e)[:300]}")
