from pathlib import Path
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse

from backend.core.auth import AuthUser, get_current_user
from backend.core.rate_limiter import enforce_ai_rate_limit
from backend.core.tenant import check_asset_access, ensure_business_access, register_asset
from backend.schemas.documents import DocumentExtractResponse
from backend.services.document_ai import UPLOADED_DOCS_DIR, extract_document_order
from backend.utils.error_handler import SarvamServiceError, raise_http_from_sarvam

router = APIRouter(prefix="/api/documents", tags=["Document AI"])


@router.post("/extract", response_model=DocumentExtractResponse, dependencies=[Depends(enforce_ai_rate_limit)])
async def extract_document(
    file: UploadFile = File(...),
    source_language: str = Form(default="hi-IN"),
    source_type: str = Form(default="handwritten"),
    user: AuthUser = Depends(get_current_user),
):
    ensure_business_access(user)
    content = await file.read()
    try:
        res = extract_document_order(
            filename=file.filename or "order_chit.jpg",
            content=content,
            content_type=file.content_type,
            source_language=source_language,
            source_type=source_type,
        )
        if res.get("document_url"):
            register_asset(Path(res["document_url"]).name, "document", user)
        return res
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.get("/files/{filename}")
def get_uploaded_document(filename: str, user: AuthUser = Depends(get_current_user)):
    safe_name = Path(filename).name
    check_asset_access(safe_name, user)
    path = UPLOADED_DOCS_DIR / safe_name
    if not path.exists():
        raise HTTPException(status_code=404, detail="Uploaded document not found")
    return FileResponse(path=path)
