
import hmac
import json
import logging
import os
import re
import subprocess
import sys
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Security
from fastapi.security import APIKeyHeader


# ============================================================
# API KEY AUTHENTICATION
# ============================================================

api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,
)


def require_api_key(
    provided_key: str | None = Security(api_key_header),
):
    expected_key = os.getenv("CLAIMGRAPH_API_KEY")

    if (
        not expected_key
        or not provided_key
        or not hmac.compare_digest(provided_key, expected_key)
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key.",
        )


# ============================================================
# FASTAPI APPLICATION
# ============================================================

app = FastAPI(
    title="ClaimGraph AI",
    description="Knowledge Graph RAG healthcare claims intelligence API",
    version="0.1.0",
)

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def validate_claim_id(claim_id: str):
    """Validate synthetic claim ID format."""
    if not re.fullmatch(r"CLM-\d{5}", claim_id):
        raise HTTPException(
            status_code=400,
            detail="Invalid claim ID format.",
        )


# ============================================================
# PUBLIC ENDPOINTS
# ============================================================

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


# ============================================================
# CLAIM INVESTIGATION
# ============================================================

@app.get(
    "/claims/{claim_id}/investigation",
    dependencies=[Depends(require_api_key)],
)
def get_investigation(claim_id: str):
    """Run an investigation and return its structured report."""

    validate_claim_id(claim_id)

    report_path = PROJECT_ROOT / f"investigation_{claim_id}.json"

    output_paths = [
        report_path,
        PROJECT_ROOT / f"investigation_{claim_id}_ai.txt",
        PROJECT_ROOT / f"investigation_{claim_id}_patient.txt",
    ]

    # Prevent stale outputs from being reused.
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

    
    
    # Report AI generation status without logging claim details.
    for line in result.stdout.splitlines():
        if line.startswith((
            "AI explanation unavailable:",
            "Patient explanation unavailable:",
            "AI explanation saved:",
            "Patient explanation saved:",
        )):
            # Avoid exposing provider error details or credentials.
            if "unavailable:" in line:
                logging.warning(
                    "Explanation generation failed: %s",
                    line.split(":", 1)[0],
                )
            else:
                logging.info("%s", line)

    # Report AI generation status without logging claim details.
    for line in result.stdout.splitlines():
        if line.startswith((
            "AI explanation unavailable:",
            "Patient explanation unavailable:",
            "AI explanation saved:",
            "Patient explanation saved:",
        )):
            # Avoid exposing provider error details or credentials.
            if "unavailable:" in line:
                logging.warning(
                    "Explanation generation failed: %s",
                    line.split(":", 1)[0],
                )
            else:
                logging.info("%s", line)
   if result.stdout:
    logging.warning(
        "Investigation output for %s:\n%s",
        claim_id,
        result.stdout[-6000:],
    )
    if result.returncode != 0:
    
        logging.error(
            "Investigation failed for %s (exit code %s)\nSTDERR:\n%s",
            claim_id,
            result.returncode,
            result.stderr[-4000:],
        )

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


# ============================================================
# AI-GENERATED EXPLANATION
# ============================================================

@app.get(
    "/claims/{claim_id}/explanation",
    dependencies=[Depends(require_api_key)],
)
def get_ai_explanation(claim_id: str):
    """Return a validated AI-generated explanation."""

    validate_claim_id(claim_id)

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


# ============================================================
# PATIENT-FRIENDLY EXPLANATION
# ============================================================

@app.get(
    "/claims/{claim_id}/patient-explanation",
    dependencies=[Depends(require_api_key)],
)
def get_patient_explanation(claim_id: str):
    """Return a validated patient-friendly explanation."""

    validate_claim_id(claim_id)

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


# ============================================================
# KNOWLEDGE GRAPH VISUALISATION
# ============================================================

@app.get(
    "/claims/{claim_id}/graph",
    dependencies=[Depends(require_api_key)],
)
def get_graph_visualisation(claim_id: str):
    """Return graph nodes and relationships for a claim."""

    validate_claim_id(claim_id)

    from claimgraph.graph_service import get_claim_graph

    try:
        graph = get_claim_graph(claim_id)

    except Exception:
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


# ============================================================
# CLAIM EVIDENCE VERIFICATION
# ============================================================

@app.get(
    "/claims/{claim_id}/evidence",
    dependencies=[Depends(require_api_key)],
)
def get_claim_evidence(claim_id: str):
    """Retrieve and validate synthetic claim-level evidence."""

    validate_claim_id(claim_id)

    from claimgraph.claim_evidence_store import load_claim_evidence
    from claimgraph.claim_evidence_verifier import verify_claim_evidence
    from claimgraph.graph_service import get_claim_graph

    # Retrieve the claim from Neo4j.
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

    # Retrieve evidence from PostgreSQL.
    try:
        evidence = load_claim_evidence(claim_id)

    except Exception:
        logging.exception("Claim evidence retrieval failed")

        raise HTTPException(
            status_code=503,
            detail="Evidence storage unavailable.",
        )

    # Validate evidence against claim information.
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

# ============================================================
# PUBLIC PORTFOLIO DEMO
# Synthetic claim only — existing API remains authenticated.
# ============================================================

import threading
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

DEMO_CLAIM_ID = "CLM-00434"
_demo_lock = threading.Lock()

FRONTEND_DIST = Path("/opt/render/project/src/frontend/dist")


def validate_demo_claim(claim_id: str):
    if claim_id != DEMO_CLAIM_ID:
        raise HTTPException(
            status_code=404,
            detail="This demo supports CLM-00434 only.",
        )


@app.get("/api/claims/{claim_id}/investigation")
def demo_investigation(claim_id: str):
    validate_demo_claim(claim_id)

    if not _demo_lock.acquire(blocking=False):
        raise HTTPException(
            status_code=429,
            detail="A demo investigation is already running.",
        )

    try:
        return get_investigation(claim_id)
    finally:
        _demo_lock.release()


@app.get("/api/claims/{claim_id}/graph")
def demo_graph(claim_id: str):
    validate_demo_claim(claim_id)
    return get_graph_visualisation(claim_id)


@app.get("/api/claims/{claim_id}/evidence")
def demo_evidence(claim_id: str):
    validate_demo_claim(claim_id)
    return get_claim_evidence(claim_id)


@app.get("/api/claims/{claim_id}/explanation")
def demo_explanation(claim_id: str):
    validate_demo_claim(claim_id)
    return get_ai_explanation(claim_id)


@app.get("/api/claims/{claim_id}/patient-explanation")
def demo_patient_explanation(claim_id: str):
    validate_demo_claim(claim_id)
    return get_patient_explanation(claim_id)


if FRONTEND_DIST.is_dir():
    app.mount(
        "/assets",
        StaticFiles(directory=FRONTEND_DIST / "assets"),
        name="frontend-assets",
    )

    @app.get("/app")
    def frontend_home():
        return FileResponse(FRONTEND_DIST / "index.html")
