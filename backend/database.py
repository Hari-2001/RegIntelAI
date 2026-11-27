 
import sqlite3
import json
import uuid
 
from pathlib import Path
from contextlib import contextmanager
from datetime import datetime, timezone
 
 
DATA_DIR = Path(__file__).resolve().parent.parent / "data"
 
DB_PATH = DATA_DIR / "regintel.db"
 
 
def current_time():
    return datetime.now(timezone.utc).isoformat()
 
 
# ----------------------------------------
# Database connection
# ----------------------------------------
 
@contextmanager
def get_connection():
 
    connection = sqlite3.connect(
        str(DB_PATH),
        timeout=30
    )
 
    connection.row_factory = sqlite3.Row
 
    connection.execute(
        "PRAGMA foreign_keys = ON"
    )
 
    try:
 
        yield connection
 
        connection.commit()
 
    except Exception:
 
        connection.rollback()
        raise
 
    finally:
 
        connection.close()
 
 
# ----------------------------------------
# Initialize database
# ----------------------------------------
 
def init_db():
 
    DATA_DIR.mkdir(
        parents=True,
        exist_ok=True
    )
 
    with get_connection() as conn:
 
        conn.execute("""
            CREATE TABLE IF NOT EXISTS findings (
                id TEXT PRIMARY KEY,
                document_name TEXT NOT NULL,
                clause_number TEXT,
                status TEXT NOT NULL,
                severity TEXT,
                compliance_status TEXT,
                payload TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
 
        conn.execute("""
            CREATE TABLE IF NOT EXISTS audit_trail (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                finding_id TEXT NOT NULL,
                action TEXT NOT NULL,
                reviewer TEXT NOT NULL,
                comments TEXT,
                previous_value TEXT,
                updated_value TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (finding_id)
                    REFERENCES findings(id)
            )
        """)
 
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                document_hash TEXT PRIMARY KEY,
                document_name TEXT NOT NULL,
                uploaded_at TEXT NOT NULL
            )
        """)
 
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_findings_status
            ON findings(status)
        """)
 
        conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_audit_finding
            ON audit_trail(finding_id)
        """)
 
 
# ----------------------------------------
# Check duplicate document
# ----------------------------------------
 
def find_document(document_hash):
 
    with get_connection() as conn:
 
        row = conn.execute("""
            SELECT *
            FROM documents
            WHERE document_hash = ?
        """, (document_hash,)).fetchone()
 
        return dict(row) if row else None
 
 
# ----------------------------------------
# Save regulatory findings
# ----------------------------------------
 
def save_findings(
    obligations,
    document_hash=None,
    document_name=None
):
 
    results = []
 
    with get_connection() as conn:
 
        # Register document hash
 
        if document_hash:
 
            conn.execute("""
                INSERT INTO documents (
                    document_hash,
                    document_name,
                    uploaded_at
                )
                VALUES (?, ?, ?)
            """, (
                document_hash,
                document_name,
                current_time()
            ))
 
        # Save extracted findings
 
        for obligation in obligations:
 
            finding_id = str(uuid.uuid4())
 
            timestamp = current_time()
 
            finding = {
                **obligation,
                "id": finding_id,
                "status": "PENDING_REVIEW",
                "created_at": timestamp,
                "updated_at": timestamp
            }
 
            conn.execute("""
                INSERT INTO findings (
                    id,
                    document_name,
                    clause_number,
                    status,
                    severity,
                    compliance_status,
                    payload,
                    created_at,
                    updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                finding_id,
                finding["document_name"],
                finding.get("clause_number"),
                finding["status"],
                finding.get("severity"),
                finding.get("compliance_status"),
                json.dumps(finding),
                timestamp,
                timestamp
            ))
 
            conn.execute("""
                INSERT INTO audit_trail (
                    finding_id,
                    action,
                    reviewer,
                    comments,
                    previous_value,
                    updated_value,
                    created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                finding_id,
                "CREATED",
                "SYSTEM",
                "Regulatory finding generated",
                None,
                json.dumps(finding),
                timestamp
            ))
 
            results.append(finding)
 
    return results
 
 
# ----------------------------------------
# Retrieve all findings
# ----------------------------------------
 
def get_findings(status=None):
 
    with get_connection() as conn:
 
        if status:
 
            rows = conn.execute("""
                SELECT payload
                FROM findings
                WHERE status = ?
                ORDER BY created_at DESC
            """, (status,)).fetchall()
 
        else:
 
            rows = conn.execute("""
                SELECT payload
                FROM findings
                ORDER BY created_at DESC
            """).fetchall()
 
        return [
            json.loads(row["payload"])
            for row in rows
        ]
 
 
# ----------------------------------------
# Retrieve individual finding
# ----------------------------------------
 
def get_finding(finding_id):
 
    with get_connection() as conn:
 
        row = conn.execute("""
            SELECT payload
            FROM findings
            WHERE id = ?
        """, (finding_id,)).fetchone()
 
        if row is None:
            return None
 
        return json.loads(row["payload"])
 
 
# ----------------------------------------
# Retrieve audit history
# ----------------------------------------
 
def get_audit_history(finding_id):
 
    with get_connection() as conn:
 
        rows = conn.execute("""
            SELECT *
            FROM audit_trail
            WHERE finding_id = ?
            ORDER BY id
        """, (finding_id,)).fetchall()
 
        results = []
 
        for row in rows:
 
            item = dict(row)
 
            for field in (
                "previous_value",
                "updated_value"
            ):
 
                if item[field] is not None:
 
                    item[field] = json.loads(
                        item[field]
                    )
 
            results.append(item)
 
        return results
 
 
# ----------------------------------------
# Dashboard statistics
# ----------------------------------------
 
def get_dashboard_summary():
 
    findings = get_findings()
 
    active = [
        item for item in findings
        if item["status"] != "REJECTED"
    ]
 
    total = len(active)
 
    compliant = sum(
        item.get("compliance_status") == "COMPLIANT"
        for item in active
    )
 
    partial = sum(
        item.get("compliance_status") == "PARTIALLY_COMPLIANT"
        for item in active
    )
 
    non_compliant = sum(
        item.get("compliance_status") == "NON_COMPLIANT"
        for item in active
    )
 
    return {
        "total_findings": len(findings),
 
        "active_findings": total,
 
        "compliant": compliant,
 
        "partially_compliant": partial,
 
        "non_compliant": non_compliant,
 
        "review_required": sum(
            item.get("compliance_status") == "REVIEW_REQUIRED"
            for item in active
        ),
 
        "compliance_gaps": partial + non_compliant,
 
        "critical_findings": sum(
            item.get("severity") == "CRITICAL"
            for item in active
        ),
 
        "high_findings": sum(
            item.get("severity") == "HIGH"
            for item in active
        ),
 
        "pending_review": sum(
            item["status"] == "PENDING_REVIEW"
            for item in findings
        ),
 
        "approved": sum(
            item["status"] == "APPROVED"
            for item in findings
        ),
 
        "rejected": sum(
            item["status"] == "REJECTED"
            for item in findings
        ),
 
        "provisional_compliance_rate": round(
            compliant / total * 100, 2
        ) if total else 0
    }
 