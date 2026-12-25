from fastapi import APIRouter, Response
from backend.database import db_session
from backend.schemas.lab import (
    ChunkingTestRequest,
    LabSessionCreateRequest,
    PronunciationTestRequest,
    SessionFeedbackRequest,
    TakeRatingRequest,
)
from backend.services.lab_service import (
    FMCG_PRONUNCIATION_CASES,
    _parse_session,
    add_lab_feedback,
    create_lab_session,
    delete_lab_session,
    export_session_markdown,
    get_lab_session_detail,
    rate_lab_take,
    run_chunking_stress_suite,
)
from backend.utils.error_handler import SarvamServiceError, raise_http_from_sarvam

router = APIRouter(prefix="/api/lab", tags=["Bulbul v4 Pro Beta Lab"])


@router.post("/sessions")
def create_session(req: LabSessionCreateRequest):
    try:
        with db_session() as conn:
            return create_lab_session(
                conn=conn,
                test_name=req.test_name,
                test_category=req.test_category,
                language_code=req.language_code,
                speaker=req.speaker,
                script_text=req.script_text,
                dict_id=req.dict_id,
                takes_count=req.takes_count,
                output_format=req.output_format,
                temperature=req.temperature,
                pace=req.pace,
            )
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.get("/sessions")
def list_sessions():
    with db_session() as conn:
        rows = conn.execute("SELECT * FROM lab_sessions ORDER BY id DESC").fetchall()
        return {"sessions": [_parse_session(r) for r in rows]}


@router.get("/sessions/{session_id}")
def get_session(session_id: int):
    try:
        with db_session() as conn:
            return get_lab_session_detail(conn, session_id)
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.post("/sessions/{session_id}/rate")
def rate_take(session_id: int, req: TakeRatingRequest):
    try:
        with db_session() as conn:
            return rate_lab_take(
                conn=conn,
                session_id=session_id,
                take_number=req.take_number,
                pronunciation_score=req.pronunciation_score,
                naturalness_score=req.naturalness_score,
                emotion_score=req.emotion_score,
                brand_score=req.brand_score,
                overall_score=req.overall_score,
                listened=req.listened,
                mark_preferred=req.mark_preferred,
            )
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.post("/sessions/{session_id}/comments")
def comment_session(session_id: int, req: SessionFeedbackRequest):
    try:
        with db_session() as conn:
            return add_lab_feedback(
                conn=conn,
                session_id=session_id,
                take_number=req.take_number,
                comment=req.comment,
                expected_behavior=req.expected_behavior,
                observed_behavior=req.observed_behavior,
                repro_steps=req.repro_steps,
                suggested_improvement=req.suggested_improvement,
                severity=req.severity,
            )
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.get("/sessions/{session_id}/export")
def export_session(session_id: int):
    try:
        with db_session() as conn:
            md = export_session_markdown(conn, session_id)
            return Response(
                content=md,
                media_type="text/markdown; charset=utf-8",
                headers={"Content-Disposition": f'attachment; filename="bulbul_lab_session_{session_id}.md"'},
            )
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.delete("/sessions/{session_id}")
def remove_session(session_id: int):
    try:
        with db_session() as conn:
            delete_lab_session(conn, session_id)
            return {"deleted": True, "session_id": session_id}
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.post("/pronunciation-tests")
def pronunciation_tests(req: PronunciationTestRequest):
    cases = FMCG_PRONUNCIATION_CASES
    if req.brand:
        cases = [c for c in cases if c["brand"].lower() == req.brand.lower()]
    if not req.run_paired:
        return {"cases": cases}

    if not cases:
        return {"cases": [], "paired_runs": []}

    script = cases[0].get(req.language_code) or cases[0]["en-IN"]
    try:
        with db_session() as conn:
            without_dict = create_lab_session(
                conn=conn,
                test_name=f"Pronunciation ({cases[0]['brand']}) - No dict_id",
                test_category="pronunciation_baseline",
                language_code=req.language_code,
                speaker=req.speaker,
                script_text=script,
                dict_id=None,
                takes_count=1,
            )
            paired = {"without_dict_id": without_dict, "with_dict_id": None}
            if req.dict_id:
                with_dict = create_lab_session(
                    conn=conn,
                    test_name=f"Pronunciation ({cases[0]['brand']}) - With dict_id",
                    test_category="pronunciation_dict",
                    language_code=req.language_code,
                    speaker=req.speaker,
                    script_text=script,
                    dict_id=req.dict_id,
                    takes_count=1,
                )
                paired["with_dict_id"] = with_dict
            return paired
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.post("/chunking-tests")
def chunking_tests(req: ChunkingTestRequest):
    return run_chunking_stress_suite(req.custom_text)
