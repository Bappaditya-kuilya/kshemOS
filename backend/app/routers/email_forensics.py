from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from app.security import get_current_principal
from app.services.custody_ledger import vault_ledger
from app.services.email_forensics_service import MAX_EML_BYTES, EmlValidationError, analyze_eml_bytes

from app.services.email_alignment_scorer import score_email_alignment
from app.services.header_parser import analyze_email_headers

router = APIRouter(prefix="/api/email-forensics", tags=["Email Header Forensics"])


class EmailHeaderRequest(BaseModel):
    raw_headers: str = Field(..., min_length=10, max_length=25000)


@router.post("/analyze")
def analyze_email_headers_endpoint(body: EmailHeaderRequest):
    try:
        return analyze_email_headers(body.raw_headers)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/alignment")
def analyze_email_alignment_endpoint(body: EmailHeaderRequest):
    """Parse SPF/DKIM/DMARC verdicts and From/Return-Path alignment to score spoofing risk."""
    try:
        return score_email_alignment(body.raw_headers)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

_bearer_scheme = HTTPBearer(auto_error=False)


@router.post("/analyze-eml")
async def analyze_eml_upload(
    file: UploadFile = File(...),
    preserve_in_vault: bool = Form(False),
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
):
    """Analyze an uploaded RFC 5322 .eml file; vault preservation requires authentication."""
    principal = None
    if credentials is not None:
        try:
            principal = get_current_principal(credentials)
        except Exception as exc:
            raise HTTPException(status_code=401, detail="Invalid authentication credentials") from exc

    if preserve_in_vault and principal is None:
        raise HTTPException(status_code=401, detail="Authentication is required to preserve evidence in the vault")

    raw_bytes = await file.read(MAX_EML_BYTES + 1)
    try:
        report = analyze_eml_bytes(file.filename or "", raw_bytes)
    except EmlValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if preserve_in_vault:
        actor = principal.subject or principal.officer_id or "authenticated-user"
        artifact = vault_ledger.intake_artifact(file.filename or "evidence.eml", raw_bytes, actor)
        report["vault_preservation"] = {
            "preserved": True,
            "eml_artifact_id": artifact["artifact_id"],
            "report_artifact_id": artifact["artifact_id"],
        }
    else:
        report["vault_preservation"] = {
            "preserved": False,
            "eml_artifact_id": None,
            "report_artifact_id": None,
        }
    return report
