
import unittest

from claimgraph.evidence_validator import validate_policy


class TestPolicyRules(unittest.TestCase):

    def validate(self, plan="PLN-001",
                 effective_date="2026-01-01",
                 title="Outpatient Therapy Coverage Policy"):
        return validate_policy(
            claim_procedure="Synthetic therapy session",
            claim_plan_id="PLN-001",
            service_date="2026-07-30",
            policy_title=title,
            policy_plan_id=plan,
            effective_date=effective_date,
        )

    def test_valid_policy(self):
        result = self.validate()
        self.assertTrue(result["applicable_candidate"])

    def test_wrong_plan(self):
        result = self.validate(plan="PLN-002")
        self.assertFalse(result["plan_match"])
        self.assertFalse(result["applicable_candidate"])

    def test_future_policy(self):
        result = self.validate(effective_date="2027-01-01")
        self.assertFalse(result["date_match"])
        self.assertFalse(result["applicable_candidate"])

    def test_missing_effective_date(self):
        result = self.validate(effective_date=None)
        self.assertFalse(result["date_match"])
        self.assertFalse(result["applicable_candidate"])

    def test_unrelated_procedure(self):
        result = self.validate(title="MRI and Diagnostic Imaging Coverage")
        self.assertFalse(result["procedure_match"])
        self.assertFalse(result["applicable_candidate"])


if __name__ == "__main__":
    unittest.main()
