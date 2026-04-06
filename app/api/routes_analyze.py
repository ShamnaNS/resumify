from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.models.schemas import (
    AnalysisRequest,
    AnalysisResponse,
    RegenerateRequest,
    RegenerateResponse,
)
from app.services.analysis_service import analyze_resume, regenerate_resume
from app.services.pdf_service import generate_pdf

router = APIRouter()


@router.post("/analyze", response_model=AnalysisResponse)
def run_analysis(request: AnalysisRequest):
    try:
        return analyze_resume(request.resume_text, request.job_description)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis error: {e}")


@router.post("/regenerate", response_model=RegenerateResponse)
def run_regeneration(request: RegenerateRequest):
    try:
        return regenerate_resume(
            request.resume_text,
            request.job_description,
            request.detected_role,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Regeneration error: {e}")


@router.post("/download-pdf")
def download_pdf(request: RegenerateRequest):
    """Generate and return a formatted PDF of the regenerated resume."""
    try:
        regen = regenerate_resume(
            request.resume_text,
            request.job_description,
            request.detected_role,
        )
        pdf_bytes = generate_pdf(regen.regenerated_resume, regen.detected_role)

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={
                "Content-Disposition": "attachment; filename=regenerated_resume.pdf"
            },
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"PDF generation error: {e}")
