
import unittest

from claimgraph.policy_classifier import classify_policy


class TestPolicyClassification(unittest.TestCase):

    def test_gold_therapy_direct(self):
        self.assertEqual(
            classify_policy("Synthetic therapy session", "POL009"),
            "DIRECT",
        )

    def test_gold_network_supporting(self):
        self.assertEqual(
            classify_policy("Synthetic therapy session", "POL010"),
            "SUPPORTING",
        )

    def test_gold_authorisation_supporting(self):
        self.assertEqual(
            classify_policy("Synthetic therapy session", "POL013"),
            "SUPPORTING",
        )

    def test_silver_therapy_direct(self):
        self.assertEqual(
            classify_policy("Synthetic therapy session", "POL008"),
            "DIRECT",
        )

    def test_surgery_policy_unrelated_to_therapy(self):
        self.assertEqual(
            classify_policy("Synthetic therapy session", "POL012"),
            "UNRELATED",
        )

    def test_imaging_policy_unrelated_to_therapy(self):
        self.assertEqual(
            classify_policy("Synthetic therapy session", "POL011"),
            "UNRELATED",
        )

    def test_unknown_policy(self):
        self.assertEqual(
            classify_policy("Synthetic therapy session", "POL999"),
            "UNKNOWN",
        )


if __name__ == "__main__":
    unittest.main()
