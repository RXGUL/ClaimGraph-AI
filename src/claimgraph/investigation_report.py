
"""Structured investigation report for ClaimGraph AI."""

from datetime import datetime, timezone
import json


def build_investigation_report(
    claim_id,
    procedure,
    plan_id,
    policy_summary,
    sufficiency,
    evidence_verification=None,
):
    """Build a JSON-compatible investigation report."""

    return {
        "report_version": "1.0",
        "claim_id": claim_id,
        "generated_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "claim": {
            "procedure": procedure,
            "plan_id": plan_id,
        },
        "policy_evidence": policy_summary,
        "evidence_sufficiency": sufficiency,
        "claim_evidence_verification": evidence_verification,
        "coverage_determination": "NOT_VERIFIED",
        "human_review_required": True,
    }
def save_investigation_report(report, filename):
    """Save a structured report as JSON."""

    with open(filename, "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2, default=str)

    return filename