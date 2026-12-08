import json
import os
import subprocess
import sys
from pathlib import Path

from fastapi import HTTPException

from fastapi import FastAPI

app = FastAPI(
    title="ClaimGraph AI",
    description="Knowledge Graph RAG healthcare claims intelligence API",
    version="0.1.0",
)


@app.get("/")
def home():
    return {
        "application": "ClaimGraph AI",
        "status": "running",
        "version": "0.1.0",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "claimgraph-api",
    }

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@app.get("/claims/{claim_id}/investigation")
def get_investigation(claim_id: str):
    """Run an investigation and return its structured report."""

    # Restrict IDs to the synthetic dataset format.
    import re

    if not re.fullmatch(r"CLM-\d{5}", claim_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid claim ID format.",
        )

    report_path = PROJECT_ROOT / f"investigation_{claim_id}.json"

    # Remove previous outputs before starting a new investigation.
    # This prevents stale reports and explanations being reused.
    output_paths = [
        report_path,
        PROJECT_ROOT / f"investigation_{claim_id}_ai.txt",
        PROJECT_ROOT / f"investigation_{claim_id}_patient.txt",
    ]

    for output_path in output_paths:
        try:
            output_path.unlink(missing_ok=True)
        except OSError:
            raise HTTPException(
                status_code=503,
                detail="Unable to prepare investigation output files.",
            )
    env = os.environ.copy()
    env["PYTHONPATH"] = str(PROJECT_ROOT / "src")

    try:
        result = subprocess.run(
            [
                sys.executable,
                "-m",
                "claimgraph.combined_investigation",
                claim_id,
            ],
            cwd=PROJECT_ROOT,
            env=env,
            capture_output=True,
            text=True,
            timeout=180,
            check=False,
        )
    except subprocess.TimeoutExpired:
        raise HTTPException(
            status_code=504,
            detail="Investigation timed out.",
        )



    if result.returncode != 0:
        print("\n========== INVESTIGATION FAILED ==========", flush=True)
        print("Return code:", result.returncode, flush=True)
        print("STDOUT:", result.stdout, flush=True)
        print("STDERR:", result.stderr, flush=True)
        print("==========================================\n", flush=True)

        raise HTTPException(
            status_code=503,
            detail="Investigation service unavailable.",
        )

    if not report_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Investigation report not found.",
        )

    with report_path.open("r", encoding="utf-8") as file:
        report = json.load(file)

    if report.get("claim_id") != claim_id:
        raise HTTPException(
            status_code=500,
            detail="Report claim ID mismatch.",
        )

    return report

@app.get("/claims/{claim_id}/explanation")
def get_ai_explanation(claim_id: str):
    """Return the previously generated AI explanation."""

    import re

    if not re.fullmatch(r"CLM-\d{5}", claim_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid claim ID format.",
        )

    report_path = PROJECT_ROOT / f"investigation_{claim_id}.json"
    explanation_path = (
        PROJECT_ROOT / f"investigation_{claim_id}_ai.txt"
    )

    if not report_path.exists() or not explanation_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Validated AI explanation not found.",
        )

    with report_path.open("r", encoding="utf-8") as file:
        report = json.load(file)

    if report.get("claim_id") != claim_id:
        raise HTTPException(
            status_code=500,
            detail="Report claim ID mismatch.",
        )

    with explanation_path.open("r", encoding="utf-8") as file:
        explanation = file.read()

    from claimgraph.ai_output_validator import validate_ai_output

    validation = validate_ai_output(report, explanation)

    if not validation["valid"]:
        raise HTTPException(
            status_code=409,
            detail="AI explanation failed validation.",
        )

    return {
        "claim_id": claim_id,
        "coverage_determination": report["coverage_determination"],
        "human_review_required": report["human_review_required"],
        "ai_explanation": explanation,
        "validation": "PASSED",
    }

@app.get("/claims/{claim_id}/patient-explanation")
def get_patient_explanation(claim_id: str):
    """Return a validated, patient-friendly claim explanation."""

    import re

    if not re.fullmatch(r"CLM-\d{5}", claim_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid claim ID format.",
        )

    report_path = PROJECT_ROOT / f"investigation_{claim_id}.json"
    explanation_path = (
        PROJECT_ROOT / f"investigation_{claim_id}_patient.txt"
    )

    if not report_path.exists() or not explanation_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Patient explanation not found.",
        )

    with report_path.open("r", encoding="utf-8") as file:
        report = json.load(file)

    if report.get("claim_id") != claim_id:
        raise HTTPException(
            status_code=500,
            detail="Report claim ID mismatch.",
        )

    with explanation_path.open("r", encoding="utf-8") as file:
        explanation = file.read()

    from claimgraph.patient_output_validator import (
        validate_patient_output,
    )

    validation = validate_patient_output(report, explanation)

    if not validation["valid"]:
        raise HTTPException(
            status_code=409,
            detail="Patient explanation failed validation.",
        )

    return {
        "claim_id": claim_id,
        "coverage_determination": report["coverage_determination"],
        "human_review_required": report["human_review_required"],
        "patient_explanation": explanation,
        "validation": "PASSED",
    }
@app.get("/claims/{claim_id}/graph")
def get_graph_visualisation(claim_id: str):
    """Return graph nodes and relationships for a claim."""

    import re
    from fastapi import HTTPException
    from claimgraph.graph_service import get_claim_graph

    if not re.fullmatch(r"CLM-\d{5}", claim_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid claim ID format.",
        )

    try:
        graph = get_claim_graph(claim_id)
    except Exception:
        import logging
        logging.exception("Knowledge graph retrieval failed")
        raise HTTPException(
            status_code=503,
            detail="Knowledge graph service unavailable.",
        )

    if not graph["nodes"]:
        raise HTTPException(
            status_code=404,
            detail="Claim not found in knowledge graph.",
        )

    return graph
@app.get("/claims/{claim_id}/evidence")
def get_claim_evidence(claim_id: str):
    """Retrieve and validate synthetic claim-level evidence."""

    import re
    import logging

    from claimgraph.claim_evidence_store import load_claim_evidence
    from claimgraph.claim_evidence_verifier import verify_claim_evidence
    from claimgraph.graph_service import get_claim_graph

    if not re.fullmatch(r"CLM-\d{5}", claim_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid claim ID format.",
        )

    # Retrieve the authoritative claim from Neo4j.
    try:
        graph = get_claim_graph(claim_id)
    except Exception:
        logging.exception("Knowledge graph retrieval failed")
        raise HTTPException(
            status_code=503,
            detail="Knowledge graph service unavailable.",
        )

    claim_properties = None

    for node in graph["nodes"]:
        properties = node.get("properties", {})

        if properties.get("claim_id") == claim_id:
            claim_properties = properties
            break

    if claim_properties is None:
        raise HTTPException(
            status_code=404,
            detail="Claim not found in knowledge graph.",
        )

    service_date = claim_properties.get("service_date")

    if service_date is None:
        raise HTTPException(
            status_code=503,
            detail="Claim service date unavailable.",
        )

    # Retrieve stored evidence from PostgreSQL.
    try:
        evidence = load_claim_evidence(claim_id)
    except Exception:
        logging.exception("Claim evidence retrieval failed")
        raise HTTPException(
            status_code=503,
            detail="Evidence storage unavailable.",
        )

    # Validate against the actual claim ID and service date.
    try:
        verification = verify_claim_evidence(
            claim_id=claim_id,
            service_date=str(service_date),
            evidence=evidence,
        )
    except (ValueError, TypeError):
        logging.exception("Claim evidence verification failed")
        raise HTTPException(
            status_code=503,
            detail="Claim evidence verification unavailable.",
        )

    # Preserve the existing frontend response structure.
    checks = {}

    for evidence_type, result in verification["checks"].items():
        record = evidence.get(evidence_type)

        checks[evidence_type] = {
            "status": result["status"],
            "service_date": (
                record.get("service_date")
                if isinstance(record, dict)
                else None
            ),
            "reason": result["reason"],
        }

    return {
        "claim_id": claim_id,
        "checks": checks,
        "all_evidence_verified": verification["all_evidence_verified"],
    }
