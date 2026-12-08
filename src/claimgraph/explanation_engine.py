
"""Generate evidence-grounded explanations for synthetic claims."""


def generate_explanation(report):
    """Generate a deterministic explanation from a claim report."""

    claim = report.get("claim", {})
    policy_data = report.get("policy_evidence", {})
    sufficiency = report.get("evidence_sufficiency", {})

    claim_id = report.get("claim_id", "UNKNOWN")
    procedure = claim.get("procedure", "Unknown procedure")
    plan_id = claim.get("plan_id", "Unknown plan")

    evidence = policy_data.get("evidence", [])

    lines = [
        f"CLAIM INVESTIGATION: {claim_id}",
        "",
        f"Procedure: {procedure}",
        f"Insurance plan: {plan_id}",
        "",
        "POLICY FINDINGS",
    ]

    for item in evidence:
        document_id = item.get("document_id", "UNKNOWN")
        title = item.get("title", "Untitled policy")
        classification = item.get("classification", "UNKNOWN")
        plan_match = item.get("plan_match", False)
        date_match = item.get("date_match", False)

        lines.append(
            f"- [{document_id}] {title}: {classification}"
        )

        chunk_id = item.get("chunk_id", "UNKNOWN")
        similarity = item.get("similarity")

        lines.append(f"  Source chunk: {chunk_id}")

        if similarity is not None:
            lines.append(
                f"  Retrieval similarity: {similarity:.3f}"
            )

        if not plan_match:
            lines.append("  Plan applicability not established.")

        if not date_match:
            lines.append("  Effective-date applicability not verified.")

    lines.extend([
        "",
        "EVIDENCE SUFFICIENCY",
        f"Status: {sufficiency.get('status', 'UNKNOWN')}",
    ])

    missing = sufficiency.get("missing_evidence", [])
    failed = sufficiency.get("failed_evidence", [])

    if missing:
        lines.append("Missing verification:")
        for item in missing:
            lines.append(f"- {item}")

    if failed:
        lines.append("Failed verification:")
        for item in failed:
            lines.append(f"- {item}")

    lines.extend([
        "",
        "FINAL ASSESSMENT",
        "Coverage determination: NOT VERIFIED",
        "Recommendation: Human review required.",
        "No automatic approval or denial has been made.",
    ])

    return "\n".join(lines)
