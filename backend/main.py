
import logging
import threading
import hashlib
import sqlite3
import json

from contextlib import asynccontextmanager
from fastapi import FastAPI, UploadFile, File, HTTPException
from pydantic import BaseModel
from starlette.concurrency import run_in_threadpool

from ai_service import extract_obligations
from pdf_service import extract_pdf_pages, split_clauses
from policy_service import analyze_compliance
from confidence_service import calculate_confidence, enrich_findings
from review_service import review_finding
from regulatory_service import list_regulations, get_regulation
from deadline_service import get_deadline_tracker
from amendment_service import generate_amendment

from database import (
    init_db,
    save_findings,
    get_findings,
    get_finding,
    get_audit_history,
    get_dashboard_summary,
    find_document
)


logger = logging.getLogger("uvicorn.error")

analysis_lock = threading.Lock()

MAX_FILE_SIZE = 10 * 1024 * 1024


# Application startup

@asynccontextmanager
async def lifespan(app):

    init_db()

    logger.info("RegIntel SQLite database initialized")
    logger.info("Offline regulatory library available")
    logger.info("Regulatory deadline tracker available")
    logger.info("AI policy amendment service available")

    yield


app = FastAPI(
    title="RegIntel AI",
    version="1.5",
    lifespan=lifespan
)


# Review request model

class ReviewRequest(BaseModel):

    action: str
    reviewer: str
    comments: str | None = None
    changes: dict | None = None


# Root endpoint

@app.get("/")
def root():

    return {
        "application": "RegIntel AI",
        "version": "1.5",
        "status": "UP",
        "documentation": "/docs",
        "offline_library": True,
        "deadline_tracker": True,
        "ai_policy_amendments": True
    }


# Health check

@app.get("/health")
def health():

    return {"status": "UP"}


# Common regulatory analysis engine

def analyze(content, filename, library_doc=None):

    document_hash = hashlib.sha256(
        content
    ).hexdigest()

    existing = find_document(document_hash)

    if existing:

        logger.warning(
            "Duplicate document: %s",
            filename
        )

        raise HTTPException(
            status_code=409,
            detail="Document already analyzed: "
            + existing["document_name"]
        )

    # Extract regulatory sections

    if library_doc is not None:

        logger.info(
            "Analyzing offline regulation: %s",
            filename
        )

        pages = []

        chunks = [
            (None, clause["text"])
            for clause in library_doc["clauses"]
        ]

    else:

        logger.info(
            "Analyzing uploaded PDF: %s",
            filename
        )

        try:

            pages = extract_pdf_pages(content)

        except Exception:

            logger.exception("PDF parsing failed")

            raise HTTPException(
                status_code=400,
                detail="Unable to read PDF"
            )

        if not pages:

            raise HTTPException(
                status_code=400,
                detail="No readable text found in PDF"
            )

        chunks = [
            (page["page_number"], chunk)
            for page in pages
            for chunk in split_clauses(page["text"])
        ]

    if not chunks:

        raise HTTPException(
            status_code=400,
            detail="No readable sections found"
        )

    obligations = []
    errors = []
    seen = set()

    # Extract regulatory obligations

    for index, (page, chunk) in enumerate(chunks, 1):

        logger.info(
            "Processing section %s/%s (page %s)",
            index,
            len(chunks),
            page if page is not None else "N/A"
        )

        try:

            items = extract_obligations(chunk)

            if library_doc is not None and not items:

                errors.append({
                    "section": index,
                    "page_number": None,
                    "error_type": "NO_OBLIGATION_EXTRACTED"
                })

                continue

            for item in items:

                key = (
                    index if library_doc is not None else page,
                    " ".join(item["source_text"].split()),
                    item["obligation"]
                )

                if key in seen:
                    continue

                seen.add(key)

                item.update(
                    page_number=page,
                    document_name=filename,
                    status="PENDING_REVIEW"
                )

                # Add source provenance

                if library_doc is not None:

                    source_clause = (
                        library_doc["clauses"][index - 1]
                    )

                    item.update(
                        clause_number=source_clause["reference"],
                        regulator=library_doc["regulator"],
                        circular_reference=library_doc["reference"],
                        source_url=library_doc["source_url"],
                        published_date=library_doc["published_date"],
                        source_type="CURATED_SUMMARY",
                        original_citation_verified=False,
                        citation_scope="CURATED_TEXT",
                        source_note=(
                            "Curated regulatory summary. "
                            "Not an original PDF quotation."
                        )
                    )

                else:

                    item.update(
                        source_type="UPLOADED_PDF",
                        citation_scope="UPLOADED_DOCUMENT",
                        source_note=(
                            "Evidence extracted from "
                            "the uploaded document."
                        )
                    )

                obligations.append(item)

        except Exception as exc:

            logger.exception(
                "Section %s failed",
                index
            )

            errors.append({
                "section": index,
                "page_number": page,
                "error_type": type(exc).__name__
            })

    # Determine analysis status

    if not errors:

        status = "COMPLETED"

    elif len(errors) < len(chunks):

        status = "PARTIAL"

    else:

        status = "FAILED"

    # Policy mapping and gap analysis

    try:

        if obligations:

            obligations = analyze_compliance(
                obligations
            )

        # Persist completed analyses only

        if status == "COMPLETED" and obligations:

            obligations = save_findings(
                obligations,
                document_hash=document_hash,
                document_name=filename
            )

            findings_saved = True

            logger.info(
                "Saved %s findings to database",
                len(obligations)
            )

        else:

            findings_saved = False

            logger.warning(
                "Analysis status: %s. Findings not persisted.",
                status
            )

    except sqlite3.IntegrityError:

        logger.exception(
            "Database integrity error"
        )

        if find_document(document_hash):

            raise HTTPException(
                status_code=409,
                detail="Document already analyzed"
            )

        raise HTTPException(
            status_code=500,
            detail="Database integrity error"
        )

    except Exception:

        logger.exception(
            "Mapping or persistence failed"
        )

        raise HTTPException(
            status_code=500,
            detail="Unable to save compliance findings"
        )

    # Analysis response with confidence scoring

    return {
        "document_name": filename,
        "document_hash": document_hash,

        "source_type": (
            "CURATED_SUMMARY"
            if library_doc is not None
            else "UPLOADED_PDF"
        ),

        "pages_processed": len(pages),
        "sections_total": len(chunks),
        "sections_failed": len(errors),
        "analysis_status": status,
        "findings_saved": findings_saved,
        "total_obligations": len(obligations),
        "obligations": enrich_findings(obligations),
        "errors": errors
    }


# PDF upload and analysis

@app.post("/api/regulations/analyze")
async def analyze_regulation(
    file: UploadFile = File(...)
):

    filename = file.filename or ""

    if not filename.lower().endswith(".pdf"):

        raise HTTPException(
            status_code=400,
            detail="Only PDF files are supported"
        )

    content = await file.read(
        MAX_FILE_SIZE + 1
    )

    if not content:

        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )

    if len(content) > MAX_FILE_SIZE:

        raise HTTPException(
            status_code=413,
            detail="PDF exceeds 10 MB"
        )

    if not analysis_lock.acquire(blocking=False):

        raise HTTPException(
            status_code=409,
            detail="Another AI operation is in progress"
        )

    try:

        return await run_in_threadpool(
            analyze,
            content,
            filename
        )

    finally:

        analysis_lock.release()


# Retrieve offline regulatory library

@app.get("/api/regulations/library")
def regulatory_library():

    return list_regulations()


# Analyze offline regulatory document

@app.post("/api/regulations/library/{document_id}/analyze")
async def analyze_library_document(document_id: str):

    document = get_regulation(document_id)

    if document is None:

        raise HTTPException(
            status_code=404,
            detail="Regulatory document not found"
        )

    content = json.dumps(
        document,
        sort_keys=True
    ).encode("utf-8")

    filename = (
        document["title"]
        + " [Curated Summary]"
    )

    if not analysis_lock.acquire(blocking=False):

        raise HTTPException(
            status_code=409,
            detail="Another AI operation is in progress"
        )

    try:

        return await run_in_threadpool(
            analyze,
            content,
            filename,
            document
        )

    finally:

        analysis_lock.release()


# Retrieve all findings

@app.get("/api/findings")
def list_findings(status: str | None = None):

    return enrich_findings(
        get_findings(status)
    )


# Retrieve individual finding

@app.get("/api/findings/{finding_id}")
def finding_details(finding_id: str):

    finding = get_finding(finding_id)

    if finding is None:

        raise HTTPException(
            status_code=404,
            detail="Finding not found"
        )

    return calculate_confidence(finding)


# Compliance officer review

@app.post("/api/findings/{finding_id}/review")
def review(finding_id: str, request: ReviewRequest):

    result = review_finding(
        finding_id=finding_id,
        action=request.action,
        reviewer=request.reviewer,
        comments=request.comments,
        changes=request.changes
    )

    return calculate_confidence(result)


# Audit history

@app.get("/api/findings/{finding_id}/audit")
def audit_history(finding_id: str):

    if get_finding(finding_id) is None:

        raise HTTPException(
            status_code=404,
            detail="Finding not found"
        )

    return get_audit_history(finding_id)


# Dashboard statistics

@app.get("/api/dashboard")
def dashboard():

    return get_dashboard_summary()


# NEW: Regulatory deadline tracker

@app.get("/api/deadlines")
def deadline_tracker():

    return get_deadline_tracker()


# NEW: AI-generated policy amendment

@app.post("/api/findings/{finding_id}/amendment")
async def draft_policy_amendment(finding_id: str):

    finding = get_finding(finding_id)

    if finding is None:

        raise HTTPException(
            status_code=404,
            detail="Finding not found"
        )

    if finding.get("status") == "REJECTED":

        raise HTTPException(
            status_code=400,
            detail=(
                "Cannot draft amendment "
                "for rejected finding"
            )
        )

    if finding.get("compliance_status") == "COMPLIANT":

        raise HTTPException(
            status_code=400,
            detail=(
                "No policy amendment required "
                "for compliant finding"
            )
        )

    if not analysis_lock.acquire(blocking=False):

        raise HTTPException(
            status_code=409,
            detail="Another AI operation is in progress"
        )

    try:

        logger.info(
            "Generating AI policy amendment for %s",
            finding_id
        )

        return await run_in_threadpool(
            generate_amendment,
            finding
        )

    except Exception:

        logger.exception(
            "Policy amendment generation failed"
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "Unable to generate policy amendment. "
                "Check local Ollama service."
            )
        )

    finally:

        analysis_lock.release()