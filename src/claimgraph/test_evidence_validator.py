
from claimgraph.evidence_validator import validate_policy


def run_test(name, policy_plan, effective_date):
    result = validate_policy(
        claim_procedure="Synthetic therapy session",
        claim_plan_id="PLN-001",
        service_date="2026-07-30",
        policy_title="Outpatient Therapy Coverage Policy",
        policy_plan_id=policy_plan,
        effective_date=effective_date,
    )

    print(f"\n{name}")
    print(f"Plan match: {result['plan_match']}")
    print(f"Date match: {result['date_match']}")
    print(f"Procedure match: {result['procedure_match']}")
    print(f"Applicable candidate: {result['applicable_candidate']}")

    return result


def main():
    valid = run_test(
        "TEST 1: Valid policy",
        "PLN-001",
        "2026-01-01",
    )
    assert valid["applicable_candidate"] is True

    wrong_plan = run_test(
        "TEST 2: Wrong insurance plan",
        "PLN-002",
        "2026-01-01",
    )
    assert wrong_plan["plan_match"] is False
    assert wrong_plan["applicable_candidate"] is False

    future_policy = run_test(
        "TEST 3: Future effective date",
        "PLN-001",
        "2027-01-01",
    )
    assert future_policy["date_match"] is False
    assert future_policy["applicable_candidate"] is False

    print("\nALL 3 VALIDATION TESTS PASSED")


if __name__ == "__main__":
    main()
