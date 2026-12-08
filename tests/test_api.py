
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient
from claimgraph.api import app


class TestClaimGraphAPI(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_home(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["application"],
            "ClaimGraph AI",
        )

    def test_health(self):
        response = self.client.get("/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["status"],
            "healthy",
        )

    def test_invalid_investigation_id(self):
        response = self.client.get(
            "/claims/INVALID/investigation"
        )
        self.assertEqual(response.status_code, 400)

    def test_invalid_explanation_id(self):
        response = self.client.get(
            "/claims/INVALID/explanation"
        )
        self.assertEqual(response.status_code, 400)

    def test_invalid_graph_id(self):
        response = self.client.get(
            "/claims/INVALID/graph"
        )
        self.assertEqual(response.status_code, 400)

    def test_investigation_service_failure(self):
        with patch(
            "claimgraph.api.subprocess.run"
        ) as mock_run:
            mock_run.return_value.returncode = 1
            mock_run.return_value.stdout = ""
            mock_run.return_value.stderr = "Test failure"

            response = self.client.get(
                "/claims/CLM-00002/investigation"
            )

        self.assertEqual(response.status_code, 503)

    def test_investigation_timeout(self):
        with patch(
            "claimgraph.api.subprocess.run",
            side_effect=subprocess.TimeoutExpired(
                cmd="test",
                timeout=180,
            ),
        ):
            response = self.client.get(
                "/claims/CLM-00002/investigation"
            )

        self.assertEqual(response.status_code, 504)


    def test_successful_investigation(self):
        report = {
            "claim_id": "CLM-00002",
            "coverage_determination": "NOT_VERIFIED",
            "human_review_required": True,
        }

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            report_path = root / "investigation_CLM-00002.json"

            # Simulate an existing report that the API will clear.
            report_path.write_text(
                json.dumps(report),
                encoding="utf-8",
            )

            with patch(
                "claimgraph.api.PROJECT_ROOT",
                root,
            ), patch(
                "claimgraph.api.subprocess.run"
            ) as mock_run:

                def create_report(*args, **kwargs):
                    report_path.write_text(
                        json.dumps(report),
                        encoding="utf-8",
                    )

                    return subprocess.CompletedProcess(
                        args=args[0],
                        returncode=0,
                        stdout="",
                        stderr="",
                    )

                mock_run.side_effect = create_report

                response = self.client.get(
                    "/claims/CLM-00002/investigation"
                )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["coverage_determination"],
            "NOT_VERIFIED",
        )
        self.assertTrue(
            response.json()["human_review_required"]
        )

    def test_report_claim_id_mismatch(self):
        report = {
            "claim_id": "CLM-99999",
            "coverage_determination": "NOT_VERIFIED",
        }

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            report_path = root / "investigation_CLM-00002.json"

            # Simulate an existing report that the API will clear.
            report_path.write_text(
                json.dumps(report),
                encoding="utf-8",
            )

            with patch(
                "claimgraph.api.PROJECT_ROOT",
                root,
            ), patch(
                "claimgraph.api.subprocess.run"
            ) as mock_run:

                def create_report(*args, **kwargs):
                    report_path.write_text(
                        json.dumps(report),
                        encoding="utf-8",
                    )

                    return subprocess.CompletedProcess(
                        args=args[0],
                        returncode=0,
                        stdout="",
                        stderr="",
                    )

                mock_run.side_effect = create_report

                response = self.client.get(
                    "/claims/CLM-00002/investigation"
                )

        self.assertEqual(response.status_code, 500)

    def test_missing_explanation(self):
        with tempfile.TemporaryDirectory() as temp:
            with patch(
                "claimgraph.api.PROJECT_ROOT",
                Path(temp),
            ):
                response = self.client.get(
                    "/claims/CLM-00002/explanation"
                )

        self.assertEqual(response.status_code, 404)

    def test_rejects_invalid_ai_explanation(self):
        report = {
            "claim_id": "CLM-00002",
            "coverage_determination": "NOT_VERIFIED",
            "human_review_required": True,
        }

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)

            (root / "investigation_CLM-00002.json").write_text(
                json.dumps(report),
                encoding="utf-8",
            )

            (root / "investigation_CLM-00002_ai.txt").write_text(
                "This claim is approved.",
                encoding="utf-8",
            )

            with patch(
                "claimgraph.api.PROJECT_ROOT",
                root,
            ), patch(
                "claimgraph.ai_output_validator.validate_ai_output",
                return_value={
                    "valid": False,
                    "errors": ["Unsupported coverage decision."],
                },
            ):
                response = self.client.get(
                    "/claims/CLM-00002/explanation"
                )

        self.assertEqual(response.status_code, 409)


    def test_rejects_invalid_patient_explanation(self):
        report = {
            "claim_id": "CLM-00002",
            "coverage_determination": "NOT_VERIFIED",
            "human_review_required": True,
        }

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)

            report_path = root / "investigation_CLM-00002.json"
            patient_path = root / "investigation_CLM-00002_patient.txt"

            report_path.write_text(
                json.dumps(report),
                encoding="utf-8",
            )

            patient_path.write_text(
                "Your claim is approved under plan PLN-001.",
                encoding="utf-8",
            )

            with patch(
                "claimgraph.api.PROJECT_ROOT",
                root,
            ):
                response = self.client.get(
                    "/claims/CLM-00002/patient-explanation"
                )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["detail"],
            "Patient explanation failed validation.",
        )


    def test_valid_ai_explanation(self):
        report = {
            "claim_id": "CLM-00002",
            "coverage_determination": "NOT_VERIFIED",
            "human_review_required": True,
        }

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)

            (root / "investigation_CLM-00002.json").write_text(
                json.dumps(report), encoding="utf-8"
            )
            (root / "investigation_CLM-00002_ai.txt").write_text(
                "Coverage remains unverified.",
                encoding="utf-8",
            )

            with patch("claimgraph.api.PROJECT_ROOT", root), patch(
                "claimgraph.ai_output_validator.validate_ai_output",
                return_value={"valid": True},
            ):
                response = self.client.get(
                    "/claims/CLM-00002/explanation"
                )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["validation"], "PASSED")
        self.assertEqual(
            response.json()["coverage_determination"],
            "NOT_VERIFIED",
        )

    def test_invalid_ai_explanation(self):
        report = {
            "claim_id": "CLM-00002",
            "coverage_determination": "NOT_VERIFIED",
            "human_review_required": True,
        }

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)

            (root / "investigation_CLM-00002.json").write_text(
                json.dumps(report), encoding="utf-8"
            )
            (root / "investigation_CLM-00002_ai.txt").write_text(
                "Claim approved.",
                encoding="utf-8",
            )

            with patch("claimgraph.api.PROJECT_ROOT", root), patch(
                "claimgraph.ai_output_validator.validate_ai_output",
                return_value={"valid": False},
            ):
                response = self.client.get(
                    "/claims/CLM-00002/explanation"
                )

        self.assertEqual(response.status_code, 409)

    def test_successful_graph(self):
        graph = {
            "nodes": [{"id": "CLM-00002", "label": "Claim"}],
            "edges": [],
        }

        with patch(
            "claimgraph.graph_service.get_claim_graph",
            return_value=graph,
        ):
            response = self.client.get(
                "/claims/CLM-00002/graph"
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), graph)

    def test_graph_claim_not_found(self):
        with patch(
            "claimgraph.graph_service.get_claim_graph",
            return_value={"nodes": [], "edges": []},
        ):
            response = self.client.get(
                "/claims/CLM-99999/graph"
            )

        self.assertEqual(response.status_code, 404)

    def test_graph_service_unavailable(self):
        with patch(
            "claimgraph.graph_service.get_claim_graph",
            side_effect=RuntimeError("Neo4j unavailable"),
        ):
            response = self.client.get(
                "/claims/CLM-00002/graph"
            )

        self.assertEqual(response.status_code, 503)


    def test_evidence_invalid_claim_id(self):
        response = self.client.get(
            "/claims/INVALID/evidence"
        )
        self.assertEqual(response.status_code, 400)

    def test_evidence_claim_not_found(self):
        with patch(
            "claimgraph.graph_service.get_claim_graph",
            return_value={"nodes": [], "edges": []},
        ):
            response = self.client.get(
                "/claims/CLM-00002/evidence"
            )

        self.assertEqual(response.status_code, 404)

    def test_evidence_graph_unavailable(self):
        with patch(
            "claimgraph.graph_service.get_claim_graph",
            side_effect=RuntimeError("Neo4j unavailable"),
        ):
            response = self.client.get(
                "/claims/CLM-00002/evidence"
            )

        self.assertEqual(response.status_code, 503)

    def test_evidence_storage_unavailable(self):
        graph = {
            "nodes": [
                {
                    "properties": {
                        "claim_id": "CLM-00002",
                        "service_date": "2026-05-17",
                    }
                }
            ],
            "edges": [],
        }

        with patch(
            "claimgraph.graph_service.get_claim_graph",
            return_value=graph,
        ), patch(
            "claimgraph.claim_evidence_store.load_claim_evidence",
            side_effect=RuntimeError("PostgreSQL unavailable"),
        ):
            response = self.client.get(
                "/claims/CLM-00002/evidence"
            )

        self.assertEqual(response.status_code, 503)

    def test_evidence_missing_records(self):
        graph = {
            "nodes": [
                {
                    "properties": {
                        "claim_id": "CLM-00002",
                        "service_date": "2026-05-17",
                    }
                }
            ],
            "edges": [],
        }

        with patch(
            "claimgraph.graph_service.get_claim_graph",
            return_value=graph,
        ), patch(
            "claimgraph.claim_evidence_store.load_claim_evidence",
            return_value={},
        ):
            response = self.client.get(
                "/claims/CLM-00002/evidence"
            )

        self.assertEqual(response.status_code, 200)
        self.assertFalse(
            response.json()["all_evidence_verified"]
        )

        for result in response.json()["checks"].values():
            self.assertEqual(result["status"], "MISSING")

    def test_evidence_all_records_verified(self):
        claim_id = "CLM-00002"
        service_date = "2026-05-17"

        graph = {
            "nodes": [
                {
                    "properties": {
                        "claim_id": claim_id,
                        "service_date": service_date,
                    }
                }
            ],
            "edges": [],
        }

        evidence_types = (
            "member_eligibility",
            "medical_necessity",
            "provider_network",
            "prior_authorisation",
        )

        evidence = {
            evidence_type: {
                "claim_id": claim_id,
                "service_date": service_date,
                "verified": True,
            }
            for evidence_type in evidence_types
        }

        with patch(
            "claimgraph.graph_service.get_claim_graph",
            return_value=graph,
        ), patch(
            "claimgraph.claim_evidence_store.load_claim_evidence",
            return_value=evidence,
        ):
            response = self.client.get(
                "/claims/CLM-00002/evidence"
            )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(
            response.json()["all_evidence_verified"]
        )

        for result in response.json()["checks"].values():
            self.assertEqual(result["status"], "VERIFIED")


if __name__ == "__main__":
    unittest.main()
