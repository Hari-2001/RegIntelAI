 
import re
 
from datetime import datetime, date
 
from database import get_findings
 
 
DATE_PATTERNS = [
    (
        r"\b\d{4}-\d{2}-\d{2}\b",
        "%Y-%m-%d"
    ),
    (
        r"\b\d{1,2}\s+[A-Za-z]+\s+\d{4}\b",
        "%d %B %Y"
    ),
    (
        r"\b\d{1,2}\s+[A-Za-z]+\s+\d{4}\b",
        "%d %b %Y"
    )
]
 
 
def parse_deadline(value):
 
    if not value:
        return None
 
    value = str(value)
 
    value = re.sub(
        r"(\d+)(st|nd|rd|th)\b",
        r"\1",
        value
    )
 
    for pattern, date_format in DATE_PATTERNS:
 
        match = re.search(pattern, value)
 
        if match:
 
            try:
 
                return datetime.strptime(
                    match.group(),
                    date_format
                ).date()
 
            except ValueError:
                continue
 
    return None
 
 
def get_deadline_tracker():
 
    today = date.today()
 
    findings = get_findings()
 
    deadlines = []
    ongoing_requirements = []
    unclassified = []
 
    summary = {
        "overdue": 0,
        "due_soon": 0,
        "upcoming": 0,
        "ongoing": 0,
        "total_deadlines": 0
    }
 
    for finding in findings:
 
        if finding.get("status") == "REJECTED":
            continue
 
        raw_deadline = finding.get("deadline")
 
        deadline = parse_deadline(raw_deadline)
 
        item = {
            "finding_id": finding["id"],
            "document_name": finding.get("document_name"),
            "clause_number": finding.get("clause_number"),
            "obligation": finding.get("obligation"),
            "owner": (
                finding.get("action_owner")
                or finding.get("responsible_party")
                or "Unassigned"
            ),
            "severity": finding.get("severity"),
            "compliance_status": finding.get(
                "compliance_status"
            ),
            "review_status": finding.get("status")
        }
 
        if deadline:
 
            days_remaining = (
                deadline - today
            ).days
 
            if finding.get(
                "compliance_status"
            ) == "COMPLIANT":
 
                deadline_status = "COMPLIANT"
 
            elif days_remaining < 0:
 
                deadline_status = "OVERDUE"
                summary["overdue"] += 1
 
            elif days_remaining <= 30:
 
                deadline_status = "DUE_SOON"
                summary["due_soon"] += 1
 
            else:
 
                deadline_status = "UPCOMING"
                summary["upcoming"] += 1
 
            deadlines.append({
                **item,
                "deadline": deadline.isoformat(),
                "days_remaining": days_remaining,
                "deadline_status": deadline_status
            })
 
            summary["total_deadlines"] += 1
 
        else:
 
            source = (
                str(raw_deadline or "")
                + " "
                + str(finding.get("obligation") or "")
            )
 
            match = re.search(
                r"\b(?:within|minimum(?:\s+period)?"
                r"(?:\s+of)?|at\s+least|rolling\s+period"
                r"(?:\s+of)?)\s+\d+\s*"
                r"(?:hours?|days?|months?|years?)\b"
                r"|\b(?:annually|annual|monthly|"
                r"quarterly|daily)\b",
                source,
                re.IGNORECASE
            )
 
            if match:
 
                ongoing_requirements.append({
                    **item,
                    "time_requirement": match.group(),
                    "deadline_status": "ONGOING"
                })
 
                summary["ongoing"] += 1
 
            elif raw_deadline:
 
                unclassified.append({
                    **item,
                    "time_requirement": raw_deadline,
                    "deadline_status": "REVIEW_REQUIRED"
                })
 
    deadlines.sort(
        key=lambda item: item["deadline"]
    )
 
    return {
        "summary": summary,
        "deadlines": deadlines,
        "ongoing_requirements": ongoing_requirements,
        "unclassified_requirements": unclassified
    }
 