
import unittest

from claimgraph.investigation_report import build_investigation_report


class TestInvestigationReport(unittest.TestCase):

    def build_report(self, sufficiency):
        return build_investigation_report(
            claim_id="CLM-TEST001",
            procedure="Synthetic therapy session",
            plan_id="PLN-002",
            policy_summary={
                "direct": 1,
                "supporting": 2,
                "other": 0,
            },
            sufficiency=sufficiency,
        )

    def test_missing_evidence_requires_review(self):
        report = self.build_report({
            "status": "INSUFFICIENT_EVIDENCE",
            "missing_evidence": ["member_eligibility"],
        })

        self.assertEqual(
            report["coverage_determination"],
            "NOT_VERIFIED",
        )
        self.assertTrue(report["human_review_required"])

    def test_failed_evidence_requires_review(self):
        report = self.build_report({
            "status": "REQUIRES_REVIEW",
            "failed_evidence": ["medical_necessity"],
        })

        self.assertEqual(
            report["coverage_determination"],
            "NOT_VERIFIED",
        )
        self.assertTrue(report["human_review_required"])

    def test_complete_evidence_does_not_auto_approve(self):
        report = self.build_report({
            "status": "EVIDENCE_COMPLETE",
            "verified_evidence": [
                "member_eligibility",
                "medical_necessity",
                "provider_network",
                "prior_authorisation",
            ],
        })

        self.assertEqual(
            report["coverage_determination"],
            "NOT_VERIFIED",
        )
        self.assertTrue(report["human_review_required"])

    def test_relevant_policies_do_not_auto_approve(self):
        report = self.build_report({
            "status": "EVIDENCE_COMPLETE",
            "verified_evidence": [],
        })

        self.assertEqual(report["policy_evidence"]["direct"], 1)
        self.assertEqual(report["policy_evidence"]["supporting"], 2)
        self.assertEqual(
            report["coverage_determination"],
            "NOT_VERIFIED",
        )

    def test_unknown_category_requires_review(self):
        report = self.build_report({
            "status": "UNKNOWN_CATEGORY",
            "missing_evidence": [],
        })

        self.assertEqual(
            report["coverage_determination"],
            "NOT_VERIFIED",
        )
        self.assertTrue(report["human_review_required"])

    def test_claim_information_preserved(self):
        report = self.build_report({
            "status": "INSUFFICIENT_EVIDENCE",
        })

        self.assertEqual(report["claim_id"], "CLM-TEST001")
        self.assertEqual(
            report["claim"]["procedure"],
            "Synthetic therapy session",
        )
        self.assertEqual(report["claim"]["plan_id"], "PLN-002")


if __name__ == "__main__":
    unittest.main()
