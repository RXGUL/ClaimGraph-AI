
from claimgraph.patient_output_validator import validate_patient_output


def sample_report():
    return {
        "claim_id": "CLM-00434",
        "coverage_determination": "NOT_VERIFIED",
        "human_review_required": True,
        "claim_evidence_verification": {
            "checks": {
                "member_eligibility": {"status": "MISSING"},
                "medical_necessity": {"status": "MISSING"},
                "provider_network": {"status": "MISSING"},
                "prior_authorisation": {"status": "MISSING"},
            }
        },
    }


def sample_explanation():
    return """
    Your claim is being reviewed.
    Coverage determination: NOT_VERIFIED
    Human review required: Yes

    Missing information:
    - Member eligibility
    - Medical necessity
    - Provider network
    - Prior authorisation

    Missing information does not mean the claim was denied.
    """


def test_valid_patient_explanation():
    result = validate_patient_output(
        sample_report(),
        sample_explanation(),
    )
    assert result["valid"] is True
    assert result["errors"] == []


def test_rejects_internal_plan_identifier():
    explanation = sample_explanation() + "\nPlan PLN-001"

    result = validate_patient_output(
        sample_report(),
        explanation,
    )

    assert result["valid"] is False
    assert "Internal plan identifier exposed." in result["errors"]


def test_rejects_internal_evidence_field():
    explanation = sample_explanation() + "\nmember_eligibility"

    result = validate_patient_output(
        sample_report(),
        explanation,
    )

    assert result["valid"] is False
    assert "Internal evidence field name exposed." in result["errors"]


def test_rejects_missing_coverage_determination():
    explanation = sample_explanation().replace(
        "NOT_VERIFIED", ""
    )

    result = validate_patient_output(
        sample_report(),
        explanation,
    )

    assert result["valid"] is False
    assert "Coverage determination is missing." in result["errors"]


def test_rejects_missing_human_review():
    explanation = sample_explanation().replace(
        "Human review required: Yes", ""
    )

    result = validate_patient_output(
        sample_report(),
        explanation,
    )

    assert result["valid"] is False
    assert "Human review requirement is missing." in result["errors"]


def test_rejects_missing_verification_element():
    explanation = sample_explanation().replace(
        "Prior authorisation", ""
    )

    result = validate_patient_output(
        sample_report(),
        explanation,
    )

    assert result["valid"] is False
    assert any(
        "prior_authorisation" in error
        for error in result["errors"]
    )


def test_rejects_internal_policy_identifier():
    explanation = sample_explanation() + "\nPolicy POL008"

    result = validate_patient_output(
        sample_report(),
        explanation,
    )

    assert result["valid"] is False
    assert "Internal policy identifier exposed." in result["errors"]


def test_rejects_empty_explanation():
    result = validate_patient_output(
        sample_report(),
        "",
    )

    assert result["valid"] is False
