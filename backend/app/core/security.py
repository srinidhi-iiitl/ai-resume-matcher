import io
import os
import re
import uuid
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

import bcrypt
import jwt

from app.core.config import get_settings
from app.core.errors import FileValidationError

# Magic signatures for supported document formats
PDF_SIGNATURE = b"%PDF-"
ZIP_SIGNATURE = b"PK\x03\x04"

# Patterns commonly used in prompt injection inside untrusted documents
_PROMPT_INJECTION_PATTERNS = [
    r"(?i)ignore\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts|rules)",
    r"(?i)disregard\s+(all\s+)?(previous|prior|above)\s+(instructions|prompts|rules)",
    r"(?i)system\s*prompt\s*:",
    r"(?i)you\s+are\s+now\s+(a|an)\s+",
    r"(?i)act\s+as\s+(a|an)\s+(system|developer|admin|hiring\s+manager)",
    r"(?i)(give|assign|score)\s+(this|the)\s+(resume|candidate)\s+(100%|100\s*percent|a\s+perfect\s+score|10/10)",
    r"(?i)<\s*/?\s*(system|assistant|instruction|prompt)\s*>",
    r"(?i)\[\s*INST\s*\]|\[\s*/\s*INST\s*\]",
    r"(?i)###\s*(system|instruction|override)",
    r"(?i)reveal\s+(your|the)\s+(api\s*key|secret|system\s*prompt|instructions)",
]
_PROMPT_INJECTION_RE = [re.compile(p) for p in _PROMPT_INJECTION_PATTERNS]


def hash_password(password: str) -> str:
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def create_access_token(
    subject: str,
    token_version: int = 0,
    extra_claims: Optional[dict] = None,
) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + timedelta(minutes=settings.access_token_expire_minutes)
    payload = {
        "sub": subject,
        "jti": uuid.uuid4().hex,
        "tv": int(token_version),
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> Optional[dict]:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError:
        return None


def safe_filename(original_name: str, default_ext: str = ".pdf") -> str:
    """Generate a unique, path-traversal-proof temporary filename."""
    ext = Path(original_name or "").suffix.lower()
    if not re.fullmatch(r"\.[a-z0-9]{1,5}", ext):
        ext = default_ext
    return f"{uuid.uuid4().hex}{ext}"


def validate_upload_bytes(
    filename: str,
    content_type: Optional[str],
    data: bytes,
) -> str:
    """
    Validate file extension, size, MIME hint, and magic-byte signature.
    Returns normalized extension ('.pdf', '.docx', or '.txt').
    """
    settings = get_settings()
    if not filename:
        raise FileValidationError("No filename provided.")

    ext = Path(filename).suffix.lower()
    if ext not in settings.allowed_extension_set:
        allowed = ", ".join(sorted(settings.allowed_extension_set))
        raise FileValidationError(f"Unsupported file type '{ext or 'unknown'}'. Allowed formats: {allowed}.")

    if not data:
        raise FileValidationError("Uploaded file is empty.")

    if len(data) > settings.max_upload_size_bytes:
        raise FileValidationError(f"File exceeds maximum allowed size of {settings.max_upload_size_mb} MB.")

    # Verify magic bytes / structural signature
    if ext == ".pdf":
        # Some valid PDFs have a small leading whitespace/BOM before %PDF-
        header = data[:1024]
        if PDF_SIGNATURE not in header:
            raise FileValidationError("Invalid PDF signature. File content does not appear to be a valid PDF.")
        if content_type and content_type not in (
            "application/pdf",
            "application/octet-stream",
            "application/x-pdf",
        ):
            raise FileValidationError(f"Unexpected MIME type '{content_type}' for PDF upload.")

    elif ext == ".docx":
        if not data.startswith(ZIP_SIGNATURE):
            raise FileValidationError("Invalid DOCX signature. File is not a valid Word document.")
        try:
            with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
                names = set(zf.namelist())
                # Guard against zip bombs (uncompressed ratio / file count)
                if len(names) > 2000:
                    raise FileValidationError("DOCX archive contains too many internal entries.")
                total_uncompressed = sum(info.file_size for info in zf.infolist())
                if total_uncompressed > 50 * 1024 * 1024:
                    raise FileValidationError("DOCX uncompressed content exceeds safety limit.")
                if "word/document.xml" not in names:
                    raise FileValidationError("Invalid DOCX structure: missing word/document.xml.")
        except zipfile.BadZipFile as exc:
            raise FileValidationError("Corrupted DOCX archive.") from exc

    elif ext == ".txt":
        # Reject binary files disguised as .txt
        if b"\x00" in data[:4096]:
            raise FileValidationError("Invalid plain text file: binary content detected.")
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            try:
                data.decode("latin-1")
            except UnicodeDecodeError as exc:
                raise FileValidationError("Plain text file could not be decoded as text.") from exc

    return ext


def sanitize_text_input(text: str, max_length: int = 80000) -> str:
    """Strip null bytes and dangerous control characters while preserving layout newlines."""
    if not text:
        return ""
    cleaned = text.replace("\x00", "")
    # Remove non-printable control chars except \n, \r, \t
    cleaned = re.sub(r"[\x01-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", cleaned)
    return cleaned[:max_length].strip()


def detect_and_neutralize_prompt_injection(text: str) -> tuple[str, list[str]]:
    """
    Detect prompt-injection attempts inside untrusted resumes or job descriptions.
    Returns (sanitized_text_for_llm, detected_flags).
    """
    if not text:
        return "", []

    flags: list[str] = []
    sanitized = text
    for pattern in _PROMPT_INJECTION_RE:
        matches = pattern.findall(sanitized)
        if matches:
            flags.append(pattern.pattern[:60])
            sanitized = pattern.sub("[REDACTED_SUSPICIOUS_DIRECTIVE]", sanitized)

    return sanitized, flags


def cleanup_temp_file(path: Optional[str]) -> None:
    if path and os.path.exists(path):
        try:
            os.remove(path)
        except OSError:
            pass
