from typing import Optional

from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.core.errors import NotFoundError
from app.db.models import AnalysisRecord, User
from app.db.session import get_db
from app.services.career_service import recommend_careers
from app.services.interview_service import generate_interview_questions
from app.services.report_generator import build_analysis_pdf_bytes

router = APIRouter(prefix="/api/reports", tags=["reports"])


@router.get("/{analysis_id}/pdf")
def download_analysis_pdf(
    analysis_id: str,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    rec = db.query(AnalysisRecord).filter(AnalysisRecord.id == analysis_id).first()
    if not rec:
        raise NotFoundError("Analysis record not found.")
    if rec.user_id and (not user or rec.user_id != user.id):
        raise NotFoundError("Analysis record not found.")

    parsed = rec.resume.parsed_json if rec.resume else {}
    career_recs = recommend_careers(parsed) if parsed else None
    interview_pack = (
        generate_interview_questions(
            resume_parsed=parsed,
            jd_text=rec.jd_text,
            jd_analysis=rec.result_json.get("jd_analysis", {}),
            skill_gap=rec.result_json.get("skill_gap", {}),
            count=6,
            use_gemini=False,
        )
        if parsed
        else None
    )

    pdf_bytes = build_analysis_pdf_bytes(
        title=f"{rec.job_title}{(' — ' + rec.company) if rec.company else ''}",
        match_result=rec.result_json,
        quality_result=rec.quality_json,
        ai_feedback=rec.ai_feedback_json,
        career_recs=career_recs,
        interview_pack=interview_pack,
    )
    safe_name = f"resai_report_{rec.id[:8]}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{safe_name}"'},
    )
