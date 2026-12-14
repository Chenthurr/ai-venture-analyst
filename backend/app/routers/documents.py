import logging
import os
import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app import models, schemas
from app.config import settings
from app.database import get_db
from app.deps import get_current_user, get_project_or_404
from app.services.document_parser import (
    SUPPORTED_EXTENSIONS,
    detect_file_type,
    validate_file_signature,
    parse_document,
    chunk_text,
)
from app.services.embeddings import embed_texts

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/projects/{project_id}/documents", tags=["documents"])


@router.post("", response_model=schemas.DocumentOut, status_code=201)
async def upload_document(
    project_id: str,
    file: UploadFile = File(...),
    doc_category: Optional[str] = Form(None, max_length=80),
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    project = get_project_or_404(project_id, db, user)

    original_filename = (file.filename or "upload")[:255]
    ext = os.path.splitext(original_filename)[1].lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Supported: {sorted(SUPPORTED_EXTENSIONS)}",
        )

    project_dir = os.path.join(settings.upload_dir, project_id)
    os.makedirs(project_dir, exist_ok=True)
    stored_name = f"{uuid.uuid4()}{ext}"
    file_path = os.path.join(project_dir, stored_name)

    # Stream uploads to avoid buffering unbounded request bodies in memory.
    max_bytes = settings.max_upload_mb * 1024 * 1024
    bytes_written = 0
    try:
        with open(file_path, "wb") as destination:
            while chunk := await file.read(1024 * 1024):
                bytes_written += len(chunk)
                if bytes_written > max_bytes:
                    raise HTTPException(
                        status_code=413,
                        detail=f"File exceeds {settings.max_upload_mb}MB limit",
                    )
                destination.write(chunk)
    except Exception:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise
    finally:
        await file.close()

    try:
        validate_file_signature(file_path, original_filename)
    except ValueError as exc:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    file_type = detect_file_type(original_filename)
    document = models.Document(
        project_id=project_id,
        filename=original_filename,
        file_path=file_path,
        file_type=file_type,
        doc_category=doc_category,
        status="uploaded",
    )
    db.add(document)
    try:
        db.commit()
        db.refresh(document)
    except Exception:
        db.rollback()
        if os.path.isfile(file_path):
            os.remove(file_path)
        raise

    # --- Parse synchronously (v1: no Celery worker yet -- see README roadmap) ---
    try:
        text, tables = parse_document(file_path, file_type)
        document.extracted_text = text
        document.extracted_tables = tables
        document.status = "parsed"
        db.commit()
    except Exception:  # noqa: BLE001
        logger.exception("Document parsing failed for document %s", document.id)
        db.rollback()
        document = db.query(models.Document).filter(models.Document.id == document.id).first()
        document.status = "failed"
        document.error_message = "Parsing failed. Check that the file is valid and not corrupted."
        db.commit()
        db.refresh(document)
        return document

    # --- Chunk + embed (requires OPENAI_API_KEY; if missing, leave as 'parsed') ---
    if settings.openai_api_key:
        try:
            chunks = chunk_text(text)
            if chunks:
                embeddings = embed_texts(chunks)
                if len(embeddings) != len(chunks):
                    raise RuntimeError("Embedding service returned an incomplete batch")
                for i, (content, embedding) in enumerate(zip(chunks, embeddings)):
                    db.add(models.DocumentChunk(
                        document_id=document.id,
                        project_id=project_id,
                        chunk_index=i,
                        content=content,
                        embedding=embedding,
                    ))
                document.status = "embedded"
            else:
                document.status = "parsed"
            db.commit()
        except Exception:  # noqa: BLE001
            logger.exception("Document embedding failed for document %s", document.id)
            db.rollback()
            document = db.query(models.Document).filter(models.Document.id == document.id).first()
            document.status = "failed"
            document.error_message = "Embedding failed. Check AI service configuration and try again."
            db.commit()

    db.refresh(document)
    return document


@router.get("", response_model=List[schemas.DocumentOut])
def list_documents(
    project_id: str,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    get_project_or_404(project_id, db, user)
    return (
        db.query(models.Document)
        .filter(models.Document.project_id == project_id)
        .order_by(models.Document.created_at.desc())
        .all()
    )


@router.delete("/{document_id}", status_code=204)
def delete_document(
    project_id: str,
    document_id: str,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    get_project_or_404(project_id, db, user)
    try:
        normalized_document_id = str(uuid.UUID(document_id))
    except (ValueError, TypeError, AttributeError):
        raise HTTPException(status_code=404, detail="Document not found")
    doc = (
        db.query(models.Document)
        .filter(models.Document.id == normalized_document_id, models.Document.project_id == project_id)
        .first()
    )
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    file_path = doc.file_path
    db.delete(doc)
    db.commit()
    try:
        if os.path.isfile(file_path):
            os.remove(file_path)
    except OSError:
        logger.exception("Could not remove uploaded file after document deletion: %s", file_path)
    return None
