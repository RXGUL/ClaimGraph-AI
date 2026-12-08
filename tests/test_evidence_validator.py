
import unittest

from claimgraph.evidence_validator import validate_policy


class TestEvidenceValidator(unittest.TestCase):

    def validate(self, **overrides):
        data = {
            "claim_procedure": "Synthetic therapy session",
            "claim_plan_id": "PLN-002",
            "service_date": "2026-05-17",
            "policy_title": "Gold Outpatient Therapy Coverage",
            "policy_plan_id": "PLN-002",
            "effective_date": "2026-01-01",
        }

        data.update(overrides)
        return validate_policy(**data)

    def test_valid_policy(self):
        result = self.validate()

        self.assertTrue(result["plan_match"])
        self.assertTrue(result["date_match"])
        self.assertTrue(result["procedure_match"])
        self.assertTrue(result["applicable_candidate"])

    def test_wrong_insurance_plan(self):
        result = self.validate(
            policy_plan_id="PLN-001"
        )

        self.assertFalse(result["plan_match"])
        self.assertFalse(result["applicable_candidate"])

    def test_future_effective_date(self):
        result = self.validate(
            effective_date="2027-01-01"
        )

        self.assertFalse(result["date_match"])
        self.assertFalse(result["applicable_candidate"])

    def test_missing_effective_date(self):
        result = self.validate(
            effective_date=None
        )

        self.assertFalse(result["date_match"])
        self.assertFalse(result["applicable_candidate"])

    def test_unrelated_procedure(self):
        result = self.validate(
            policy_title="Gold Diagnostic Imaging Coverage"
        )

        self.assertFalse(result["procedure_match"])
        self.assertFalse(result["applicable_candidate"])

    def test_provider_network_policy(self):
        result = self.validate(
            policy_title="Gold Provider Network Coverage"
        )

        self.assertTrue(result["procedure_match"])
        self.assertTrue(result["applicable_candidate"])

    def test_acl_policy_not_applicable_to_therapy(self):
        result = self.validate(
            policy_title="ACL Reconstruction Authorisation"
        )

        self.assertFalse(result["procedure_match"])
        self.assertFalse(result["applicable_candidate"])

    def test_effective_date_equal_to_service_date(self):
        result = self.validate(
            effective_date="2026-05-17"
        )

        self.assertTrue(result["date_match"])
        self.assertTrue(result["applicable_candidate"])

    def test_unknown_procedure(self):
        result = self.validate(
            claim_procedure="Synthetic unknown procedure"
        )

        self.assertFalse(result["procedure_match"])
        self.assertFalse(result["applicable_candidate"])


if __name__ == "__main__":
    unittest.main()
