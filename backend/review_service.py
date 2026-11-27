 
import json
 
from fastapi import HTTPException
 
from database import (
    get_connection,
    current_time
)
 
 
EDITABLE_FIELDS = {
    "obligation",
    "responsible_party",
    "deadline",
    "compliance_status",
    "severity",
    "gap_description",
    "recommended_action",
    "action_owner"
}
 
 
ALLOWED_COMPLIANCE_STATUS = {
    "COMPLIANT",
    "PARTIALLY_COMPLIANT",
    "NON_COMPLIANT",
    "REVIEW_REQUIRED"
}
 
 
ALLOWED_SEVERITY = {
    "NONE",
    "LOW",
    "MEDIUM",
    "HIGH",
    "CRITICAL",
    "UNKNOWN"
}
 
 
def review_finding(
    finding_id,
    action,
    reviewer,
    comments=None,
    changes=None
):
 
    action = action.upper().strip()
    reviewer = reviewer.strip()
    comments = (comments or "").strip()
 
    if not reviewer:
 
        raise HTTPException(
            status_code=400,
            detail="Reviewer name is required"
        )
 
    if action not in {
        "APPROVE",
        "REJECT",
        "EDIT"
    }:
 
        raise HTTPException(
            status_code=400,
            detail="Invalid review action"
        )
 
    if action in {"REJECT", "EDIT"} and not comments:
 
        raise HTTPException(
            status_code=400,
            detail="Review comments are required"
        )
 
    if action != "EDIT" and changes:
 
        raise HTTPException(
            status_code=400,
            detail="Changes are allowed only for EDIT"
        )
 
    with get_connection() as conn:
 
        conn.execute("BEGIN IMMEDIATE")
 
        row = conn.execute("""
            SELECT payload
            FROM findings
            WHERE id = ?
        """, (finding_id,)).fetchone()
 
        if row is None:
 
            raise HTTPException(
                status_code=404,
                detail="Finding not found"
            )
 
        previous = json.loads(row["payload"])
 
        if previous["status"] != "PENDING_REVIEW":
 
            raise HTTPException(
                status_code=409,
                detail="Finding has already been reviewed"
            )
 
        updated = dict(previous)
 
        if action == "APPROVE":
 
            if not updated.get("citation_verified"):
 
                raise HTTPException(
                    status_code=400,
                    detail="Source citation is not verified"
                )
 
            if updated.get(
                "compliance_status"
            ) == "REVIEW_REQUIRED":
 
                raise HTTPException(
                    status_code=400,
                    detail="Resolve assessment before approval"
                )
 
            updated["status"] = "APPROVED"
 
        elif action == "REJECT":
 
            updated["status"] = "REJECTED"
 
        elif action == "EDIT":
 
            if not changes:
 
                raise HTTPException(
                    status_code=400,
                    detail="No changes provided"
                )
 
            for field, value in changes.items():
 
                if field not in EDITABLE_FIELDS:
 
                    raise HTTPException(
                        status_code=400,
                        detail=f"Field cannot be edited: {field}"
                    )
 
                if not isinstance(value, str):
 
                    raise HTTPException(
                        status_code=400,
                        detail=f"Invalid value for {field}"
                    )
 
                value = value.strip()
 
                if not value:
 
                    raise HTTPException(
                        status_code=400,
                        detail=f"Empty value for {field}"
                    )
 
                if (
                    field == "compliance_status"
                    and value not in ALLOWED_COMPLIANCE_STATUS
                ):
 
                    raise HTTPException(
                        status_code=400,
                        detail="Invalid compliance status"
                    )
 
                if (
                    field == "severity"
                    and value not in ALLOWED_SEVERITY
                ):
 
                    raise HTTPException(
                        status_code=400,
                        detail="Invalid severity"
                    )
 
                updated[field] = value
 
            updated["status"] = "PENDING_REVIEW"
 
            updated["human_edited"] = True
 
            updated["interpretation_requires_review"] = True
 
        timestamp = current_time()
 
        updated["reviewer"] = reviewer
        updated["review_comments"] = comments
        updated["updated_at"] = timestamp
 
        if action == "APPROVE":
 
            updated["interpretation_requires_review"] = False
            updated["reviewed_at"] = timestamp
 
        elif action == "REJECT":
 
            updated["reviewed_at"] = timestamp
 
        conn.execute("""
            UPDATE findings
            SET
                status = ?,
                severity = ?,
                compliance_status = ?,
                payload = ?,
                updated_at = ?
            WHERE id = ?
        """, (
            updated["status"],
            updated.get("severity"),
            updated.get("compliance_status"),
            json.dumps(updated),
            timestamp,
            finding_id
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
            action,
            reviewer,
            comments,
            json.dumps(previous),
            json.dumps(updated),
            timestamp
        ))
 
    return updated
 