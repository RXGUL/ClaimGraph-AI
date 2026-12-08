
import unittest

from claimgraph.claim_evidence_verifier import verify_claim_evidence


CLAIM_ID = "CLM-00002"
SERVICE_DATE = "2026-05-17"

CHECKS = (
    "member_eligibility",
    "medical_necessity",
    "provider_network",
    "prior_authorisation",
)


def make_evidence():
    return {
        check: {
            "claim_id": CLAIM_ID,
            "service_date": SERVICE_DATE,
            "verified": True,
        }
        for check in CHECKS
    }


class TestClaimEvidenceVerifier(unittest.TestCase):

    def test_all_evidence_verified(self):
        result = verify_claim_evidence(
            CLAIM_ID, SERVICE_DATE, make_evidence()
        )

        self.assertTrue(result["all_evidence_verified"])

        for check in CHECKS:
            self.assertEqual(
                result["checks"][check]["status"],
                "VERIFIED",
            )

    def test_missing_evidence(self):
        evidence = make_evidence()
        del evidence["prior_authorisation"]

        result = verify_claim_evidence(
            CLAIM_ID, SERVICE_DATE, evidence
        )

        self.assertFalse(result["all_evidence_verified"])
        self.assertEqual(
            result["checks"]["prior_authorisation"]["status"],
            "MISSING",
        )

    def test_wrong_claim_id(self):
        evidence = make_evidence()
        evidence["member_eligibility"]["claim_id"] = "CLM-99999"

        result = verify_claim_evidence(
            CLAIM_ID, SERVICE_DATE, evidence
        )

        self.assertEqual(
            result["checks"]["member_eligibility"]["status"],
            "UNVERIFIED",
        )

    def test_wrong_service_date(self):
        evidence = make_evidence()
        evidence["provider_network"]["service_date"] = "2026-01-01"

        result = verify_claim_evidence(
            CLAIM_ID, SERVICE_DATE, evidence
        )

        self.assertEqual(
            result["checks"]["provider_network"]["status"],
            "UNVERIFIED",
        )

    def test_unverified_evidence(self):
        evidence = make_evidence()
        evidence["medical_necessity"]["verified"] = False

        result = verify_claim_evidence(
            CLAIM_ID, SERVICE_DATE, evidence
        )

        self.assertEqual(
            result["checks"]["medical_necessity"]["status"],
            "UNVERIFIED",
        )

    def test_no_automatic_coverage_approval(self):
        result = verify_claim_evidence(
            CLAIM_ID, SERVICE_DATE, make_evidence()
        )

        self.assertEqual(
            result["coverage_determination"],
            "NOT_VERIFIED",
        )
        self.assertTrue(result["human_review_required"])

    def test_empty_evidence(self):
        result = verify_claim_evidence(
            CLAIM_ID, SERVICE_DATE, {}
        )

        self.assertFalse(result["all_evidence_verified"])

        for check in CHECKS:
            self.assertEqual(
                result["checks"][check]["status"],
                "MISSING",
            )

    def test_malformed_evidence_record(self):
        evidence = make_evidence()
        evidence["member_eligibility"] = None

        result = verify_claim_evidence(
            CLAIM_ID, SERVICE_DATE, evidence
        )

        self.assertEqual(
            result["checks"]["member_eligibility"]["status"],
            "MISSING",
        )
        self.assertFalse(result["all_evidence_verified"])

    def test_invalid_service_date(self):
        evidence = make_evidence()

        with self.assertRaises(ValueError):
            verify_claim_evidence(
                CLAIM_ID, "invalid-date", evidence
            )


if __name__ == "__main__":
    unittest.main()
