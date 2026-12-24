from typing import Optional

from fastapi import APIRouter, Depends, File, Form, Request, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app.api.deps import get_optional_user
from app.core.errors import NotFoundError
from app.core.rate_limit import check_rate_limit
from app.core.security import sanitize_text_input, validate_upload_bytes
from app.db.models import AnalysisRecord, JobDescriptionRecord, ResumeRecord, User
from app.db.session import get_db
from app.schemas.api import (
    CompareResumesRequest,
    ResumeExportRequest,
    ResumeSaveVersionRequest,
    SaveJDRequest,
)
from app.services.jd_analyzer import analyze_job_description
from app.services.matcher import run_hybrid_match
from app.services.quality_checker import check_resume_quality
from app.services.resume_exporter import (
    build_resume_docx_bytes,
    build_resume_pdf_bytes,
    find_unresolved_placeholders,
    resume_dict_to_plain_text,
)
from app.services.resume_parser import parse_resume_bytes, parse_resume_text

router = APIRouter(prefix="/api", tags=["resumes"])


@router.get("/resumes")
def list_resumes(
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    q = db.query(ResumeRecord)
    if user:
        q = q.filter(ResumeRecord.user_id == user.id)
    else:
        q = q.filter(ResumeRecord.user_id.is_(None))
    rows = q.order_by(ResumeRecord.created_at.desc()).limit(50).all()
    return {
        "resumes": [
            {
                "id": r.id,
                "label": r.label,
                "original_filename": r.original_filename,
                "file_type": r.file_type,
                "version_number": r.version_number,
                "skill_count": r.skill_count,
                "quality_score": r.quality_score,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }


@router.post("/resumes/upload", status_code=201)
async def upload_resume_only(
    request: Request,
    resume: UploadFile = File(...),
    label: str = Form(""),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    check_rate_limit(request, bucket="upload", limit_override=20)
    data = await resume.read()
    ext = validate_upload_bytes(resume.filename or "", resume.content_type, data)
    parsed = parse_resume_bytes(data, ext).to_dict()
    quality = check_resume_quality(parsed)

    q = db.query(ResumeRecord)
    q = q.filter(ResumeRecord.user_id == user.id) if user else q.filter(ResumeRecord.user_id.is_(None))
    ver = q.count() + 1

    rec = ResumeRecord(
        user_id=user.id if user else None,
        label=(label.strip() or resume.filename or f"Resume v{ver}")[:160],
        original_filename=(resume.filename or f"resume{ext}")[:255],
        file_type=parsed.get("file_type", "txt"),
        version_number=ver,
        parsed_json=parsed,
        skill_count=len(parsed.get("skills", [])),
        quality_score=quality.get("quality_score"),
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)

    summary = {k: v for k, v in parsed.items() if k != "raw_text"}
    summary["text_preview"] = parsed.get("raw_text", "")[:1200]
    return {
        "id": rec.id,
        "label": rec.label,
        "version_number": rec.version_number,
        "skill_count": rec.skill_count,
        "quality": quality,
        "parsed_resume": summary,
    }


@router.post("/resumes/compare")
def compare_resumes(
    payload: CompareResumesRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    rec_a = db.query(ResumeRecord).filter(ResumeRecord.id == payload.resume_id_a).first()
    rec_b = db.query(ResumeRecord).filter(ResumeRecord.id == payload.resume_id_b).first()
    if not rec_a or not rec_b:
        raise NotFoundError("One or both resume versions were not found.")
    for r in (rec_a, rec_b):
        if r.user_id and (not user or r.user_id != user.id):
            raise NotFoundError("Resume not found.")

    jd_clean = sanitize_text_input(payload.job_description, max_length=40000)
    match_a = run_hybrid_match(rec_a.parsed_json, jd_clean)
    match_b = run_hybrid_match(rec_b.parsed_json, jd_clean)
    qual_a = check_resume_quality(rec_a.parsed_json)
    qual_b = check_resume_quality(rec_b.parsed_json)

    skills_a = {s["canonical"]: s["display_name"] for s in match_a["skill_gap"]["matched_skills"]}
    skills_b = {s["canonical"]: s["display_name"] for s in match_b["skill_gap"]["matched_skills"]}

    dim_deltas = []
    for key in match_a["breakdown"]:
        sa = match_a["breakdown"][key]["score"]
        sb = match_b["breakdown"][key]["score"]
        dim_deltas.append(
            {
                "dimension": key,
                "label": match_a["breakdown"][key]["label"],
                "score_a": sa,
                "score_b": sb,
                "delta": round(sb - sa, 1) if (sa is not None and sb is not None) else None,
            }
        )

    return {
        "resume_a": {
            "id": rec_a.id,
            "label": rec_a.label,
            "version_number": rec_a.version_number,
            "overall_score": match_a["overall_score"],
            "quality_score": qual_a["quality_score"],
            "required_coverage": match_a["coverage"]["required_skill_coverage"],
            "preferred_coverage": match_a["coverage"]["preferred_skill_coverage"],
            "matched_skills": list(skills_a.values()),
        },
        "resume_b": {
            "id": rec_b.id,
            "label": rec_b.label,
            "version_number": rec_b.version_number,
            "overall_score": match_b["overall_score"],
            "quality_score": qual_b["quality_score"],
            "required_coverage": match_b["coverage"]["required_skill_coverage"],
            "preferred_coverage": match_b["coverage"]["preferred_skill_coverage"],
            "matched_skills": list(skills_b.values()),
        },
        "overall_delta": round(match_b["overall_score"] - match_a["overall_score"], 1),
        "quality_delta": round(qual_b["quality_score"] - qual_a["quality_score"], 1),
        "skills_added": sorted([skills_b[k] for k in set(skills_b) - set(skills_a)]),
        "skills_removed": sorted([skills_a[k] for k in set(skills_a) - set(skills_b)]),
        "dimension_deltas": dim_deltas,
        "summary": (
            f"'{rec_b.label}' scores {abs(round(match_b['overall_score'] - match_a['overall_score'], 1))} pts "
            f"{'higher' if match_b['overall_score'] >= match_a['overall_score'] else 'lower'} than '{rec_a.label}' "
            f"for this job description."
        ),
    }


@router.delete("/resumes/{resume_id}")
def delete_resume(
    resume_id: str,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    rec = db.query(ResumeRecord).filter(ResumeRecord.id == resume_id).first()
    if not rec:
        raise NotFoundError("Resume not found.")
    if rec.user_id and (not user or rec.user_id != user.id):
        raise NotFoundError("Resume not found.")
    db.delete(rec)
    db.commit()
    return {"deleted": True, "id": resume_id}


@router.get("/jds")
def list_saved_jds(
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    q = db.query(JobDescriptionRecord)
    q = q.filter(JobDescriptionRecord.user_id == user.id) if user else q.filter(JobDescriptionRecord.user_id.is_(None))
    rows = q.order_by(JobDescriptionRecord.created_at.desc()).limit(50).all()
    return {
        "job_descriptions": [
            {
                "id": j.id,
                "title": j.title,
                "company": j.company,
                "raw_text": j.raw_text,
                "role_category": j.analysis_json.get("role_category") if j.analysis_json else None,
                "seniority_level": j.analysis_json.get("seniority_level") if j.analysis_json else None,
                "created_at": j.created_at.isoformat() if j.created_at else None,
            }
            for j in rows
        ]
    }


@router.post("/jds", status_code=201)
def save_jd(
    payload: SaveJDRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    cleaned = sanitize_text_input(payload.raw_text, max_length=40000)
    analysis = analyze_job_description(cleaned)
    rec = JobDescriptionRecord(
        user_id=user.id if user else None,
        title=payload.title.strip(),
        company=payload.company.strip() or None,
        raw_text=cleaned,
        analysis_json=analysis,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "title": rec.title, "company": rec.company, "analysis": analysis}


@router.post("/resumes/export/pdf")
def export_resume_pdf(payload: ResumeExportRequest):
    placeholders = find_unresolved_placeholders(payload.resume)
    pdf_bytes = build_resume_pdf_bytes(payload.resume, template=payload.template)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="resai_optimized_resume.pdf"',
            "X-ResAi-Placeholder-Count": str(len(placeholders)),
        },
    )


@router.post("/resumes/export/docx")
def export_resume_docx(payload: ResumeExportRequest):
    placeholders = find_unresolved_placeholders(payload.resume)
    docx_bytes = build_resume_docx_bytes(payload.resume, template=payload.template)
    return Response(
        content=docx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        headers={
            "Content-Disposition": 'attachment; filename="resai_optimized_resume.docx"',
            "X-ResAi-Placeholder-Count": str(len(placeholders)),
        },
    )


@router.post("/resumes/save-and-reanalyze", status_code=201)
def save_builder_version_and_reanalyze(
    payload: ResumeSaveVersionRequest,
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
):
    plain_text = resume_dict_to_plain_text(payload.resume)
    parsed = parse_resume_text(plain_text, file_type="builder").to_dict()
    quality = check_resume_quality(parsed)

    version_num = 1
    if payload.parent_resume_id:
        prev = db.query(ResumeRecord).filter(ResumeRecord.id == payload.parent_resume_id).first()
        if prev and (not prev.user_id or (user and prev.user_id == user.id)):
            version_num = prev.version_number + 1

    rec = ResumeRecord(
        user_id=user.id if user else None,
        label=payload.label.strip()[:160],
        original_filename="builder_version.txt",
        file_type="builder",
        version_number=version_num,
        parent_resume_id=payload.parent_resume_id,
        parsed_json=parsed,
        skill_count=len(parsed.get("skills", [])),
        quality_score=quality.get("quality_score"),
    )
    db.add(rec)
    db.flush()

    reanalysis = None
    analysis_id = None
    if payload.job_description and len(payload.job_description.strip()) >= 20:
        jd_clean = sanitize_text_input(payload.job_description, max_length=40000)
        reanalysis = run_hybrid_match(parsed, jd_clean, custom_weights=user.preferred_weights if user else None)
        a_rec = AnalysisRecord(
            user_id=user.id if user else None,
            resume_id=rec.id,
            job_title=payload.job_title[:180],
            company=payload.company[:140] or None,
            jd_text=jd_clean,
            overall_score=reanalysis["overall_score"],
            match_tier=reanalysis["match_tier"],
            embedding_backend=reanalysis["embedding_backend"],
            result_json=reanalysis,
            quality_json=quality,
        )
        db.add(a_rec)
        db.flush()
        analysis_id = a_rec.id

    db.commit()
    db.refresh(rec)

    parsed_summary = {k: v for k, v in parsed.items() if k != "raw_text"}
    parsed_summary["text_preview"] = parsed.get("raw_text", "")[:1200]
    return {
        "resume_id": rec.id,
        "analysis_id": analysis_id,
        "version_number": rec.version_number,
        "label": rec.label,
        "parsed_resume": parsed_summary,
        "quality": quality,
        "match": reanalysis,
    }
