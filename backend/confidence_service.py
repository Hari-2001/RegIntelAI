 
def calculate_confidence(finding):
 
    criteria = [
        (
            "Regulatory citation verified",
            finding.get("citation_verified") is True,
            35
        ),
        (
            "Clause number available",
            bool(finding.get("clause_number")),
            15
        ),
        (
            "Internal policy evidence available",
            bool(finding.get("policy_evidence")),
            15
        ),
        (
            "Control evidence available",
            bool(finding.get("control_evidence")),
            15
        ),
        (
            "Responsible party identified",
            bool(finding.get("responsible_party")),
            10
        ),
        (
            "Obligation text available",
            bool(finding.get("obligation")),
            10
        )
    ]
 
    score = 0
    breakdown = []
 
    for criterion, satisfied, weight in criteria:
 
        points = weight if satisfied else 0
 
        score += points
 
        breakdown.append({
            "criterion": criterion,
            "satisfied": satisfied,
            "points": points,
            "maximum_points": weight
        })
 
    # Unverified citations cannot receive
    # medium or high confidence.
    if not finding.get("citation_verified"):
        score = min(score, 59)
 
    if score >= 85:
        level = "HIGH"
 
    elif score >= 60:
        level = "MEDIUM"
 
    else:
        level = "LOW"
 
    return {
        **finding,
        "confidence_score": score,
        "confidence_level": level,
        "confidence_breakdown": breakdown,
        "confidence_method": "EVIDENCE_BASED"
    }
 
 
def enrich_findings(findings):
 
    return [
        calculate_confidence(finding)
        for finding in findings
    ]
 