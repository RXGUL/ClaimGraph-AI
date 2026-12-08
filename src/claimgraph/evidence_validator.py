
from datetime import date


def validate_policy(
    claim_procedure,
    claim_plan_id,
    service_date,
    policy_title,
    policy_plan_id,
    effective_date,
):
    """
    Basic deterministic policy applicability checks.
    This is an initial rule-based validator.
    """

    reasons = []

    # Check insurance plan.
    plan_match = claim_plan_id == policy_plan_id

    if not plan_match:
        reasons.append("Policy belongs to a different plan.")

    # Check effective date.
    if isinstance(service_date, str):
        service_date = date.fromisoformat(service_date)

    if isinstance(effective_date, str):
        effective_date = date.fromisoformat(effective_date)

    date_match = (
        effective_date is not None
        and effective_date <= service_date
    )

    if not date_match:
        reasons.append("Policy effective date not verified.")

    # Basic procedure relevance.
    procedure = claim_procedure.lower()
    title = policy_title.lower()

    if "therapy" in procedure:
        procedure_match = (
            "therapy" in title
            or "provider network" in title
        )
    elif "mri" in procedure:
        procedure_match = (
            "mri" in title
            or "diagnostic imaging" in title
            or "provider network" in title
        )
    elif "acl" in procedure:
        procedure_match = (
            "acl" in title
            or "provider network" in title
        )
    else:
        procedure_match = False

    if not procedure_match:
        reasons.append(
            "Policy does not directly match the procedure."
        )

    applicable_candidate = (
        plan_match and date_match and procedure_match
    )

    return {
        "applicable_candidate": applicable_candidate,
        "plan_match": plan_match,
        "date_match": date_match,
        "procedure_match": procedure_match,
        "reasons": reasons,
    }
