
import unittest

from claimgraph.evidence_sufficiency import (
    assess_evidence_sufficiency,
)


class TestEvidenceSufficiency(unittest.TestCase):

    def test_therapy_all_missing(self):
        result = assess_evidence_sufficiency("THERAPY", {})

        self.assertEqual(result["status"], "INSUFFICIENT_EVIDENCE")
        self.assertEqual(len(result["missing_evidence"]), 4)

    def test_therapy_all_verified(self):
        evidence = {
            "member_eligibility": True,
            "medical_necessity": True,
            "provider_network": True,
            "prior_authorisation": True,
        }

        result = assess_evidence_sufficiency("THERAPY", evidence)

        self.assertEqual(result["status"], "EVIDENCE_COMPLETE")
        self.assertEqual(len(result["verified_evidence"]), 4)

    def test_therapy_one_missing(self):
        evidence = {
            "member_eligibility": True,
            "medical_necessity": True,
            "provider_network": True,
        }

        result = assess_evidence_sufficiency("THERAPY", evidence)

        self.assertEqual(result["status"], "INSUFFICIENT_EVIDENCE")
        self.assertIn(
            "prior_authorisation",
            result["missing_evidence"],
        )

    def test_therapy_failed_evidence(self):
        evidence = {
            "member_eligibility": False,
            "medical_necessity": True,
            "provider_network": True,
            "prior_authorisation": True,
        }

        result = assess_evidence_sufficiency("THERAPY", evidence)

        self.assertEqual(result["status"], "REQUIRES_REVIEW")
        self.assertIn(
            "member_eligibility",
            result["failed_evidence"],
        )

    def test_imaging_all_missing(self):
        result = assess_evidence_sufficiency("IMAGING", {})

        self.assertEqual(result["status"], "INSUFFICIENT_EVIDENCE")
        self.assertEqual(len(result["missing_evidence"]), 3)

    def test_imaging_all_verified(self):
        evidence = {
            "member_eligibility": True,
            "medical_necessity": True,
            "prior_authorisation": True,
        }

        result = assess_evidence_sufficiency("IMAGING", evidence)

        self.assertEqual(result["status"], "EVIDENCE_COMPLETE")

    def test_surgery_all_missing(self):
        result = assess_evidence_sufficiency("SURGERY", {})

        self.assertEqual(result["status"], "INSUFFICIENT_EVIDENCE")
        self.assertEqual(len(result["missing_evidence"]), 3)

    def test_surgery_failed_authorisation(self):
        evidence = {
            "member_eligibility": True,
            "medical_necessity": True,
            "prior_authorisation": False,
        }

        result = assess_evidence_sufficiency("SURGERY", evidence)

        self.assertEqual(result["status"], "REQUIRES_REVIEW")
        self.assertIn(
            "prior_authorisation",
            result["failed_evidence"],
        )

    def test_unknown_category(self):
        result = assess_evidence_sufficiency("UNKNOWN", {})

        self.assertEqual(result["status"], "UNKNOWN_CATEGORY")
        self.assertEqual(result["missing_evidence"], [])

    def test_none_treated_as_missing(self):
        evidence = {
            "member_eligibility": None,
            "medical_necessity": True,
            "provider_network": True,
            "prior_authorisation": True,
        }

        result = assess_evidence_sufficiency("THERAPY", evidence)

        self.assertEqual(result["status"], "INSUFFICIENT_EVIDENCE")
        self.assertIn(
            "member_eligibility",
            result["missing_evidence"],
        )


if __name__ == "__main__":
    unittest.main()
