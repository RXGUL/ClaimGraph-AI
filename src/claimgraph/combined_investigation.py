

import os
import sys
import psycopg

from claimgraph.claim_evidence_store import load_claim_evidence
from claimgraph.claim_evidence_verifier import verify_claim_evidence
from claimgraph.claim_evidence_store import load_claim_evidence
from pgvector.psycopg import register_vector
from claimgraph.claim_evidence_verifier import verify_claim_evidence
from claimgraph.investigate_claim import investigate_claim
from claimgraph.evidence_validator import validate_policy
from claimgraph.llm_provider import (
    generate_ai_explanation,
    generate_patient_explanation,
)
from claimgraph.ai_output_validator import validate_ai_output
from claimgraph.policy_classifier import (
    classify_policy,
    PROCEDURE_CATEGORIES,
)
from claimgraph.evidence_sufficiency import assess_evidence_sufficiency
from claimgraph.investigation_report import (
    build_investigation_report,
    save_investigation_report,
)
from claimgraph.explanation_engine import generate_explanation

# Synthetic plan identifiers used by the two databases.
PLAN_MAPPING = {
    "PLN-001": "PLN-001",
    "PLN-002": "PLN-002",
}

DATABASE_URL = os.environ["DATABASE_URL"]

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"




def find_policy_evidence(question, policy_plan_id, limit=3):
    """Retrieve semantically relevant and supporting policy evidence."""

    if os.getenv("EMBEDDING_MODE", "local") == "precomputed":
        import json
        from pathlib import Path

        embeddings_path = Path(
            os.environ.get(
                "PRECOMPUTED_EMBEDDINGS_PATH",
                str(
                    Path(__file__).resolve().parent
                    / "precomputed_query_embeddings.json"
                ),
            )
        ).resolve()

        with embeddings_path.open("r", encoding="utf-8") as f:
            saved_embeddings = json.load(f)

        procedure = next(
            (
                name
                for name in saved_embeddings
                if question == (
                    "What coverage, prior authorisation, "
                    "provider network and cost-sharing rules "
                    f"apply to {name}?"
                )
            ),
            None,
        )

        if procedure is None:
            raise ValueError(
                "No precomputed embedding exists for this investigation question."
            )

        embedding = saved_embeddings[procedure]

    else:
        from sentence_transformers import SentenceTransformer

        model = SentenceTransformer(MODEL_NAME)
        embedding = model.encode(question).tolist()

    sql = """
        SELECT
            d.document_id,
            d.title,
            c.chunk_id,
            c.chunk_text,
            1 - (c.embedding <=> %s::vector) AS similarity,
            d.plan_id,
            d.effective_date
        FROM policy_chunks AS c
        JOIN policy_documents AS d
            ON c.document_id = d.document_id
        WHERE d.plan_id = %s
          AND c.embedding IS NOT NULL
        ORDER BY c.embedding <=> %s::vector
        LIMIT %s
    """

    with psycopg.connect(DATABASE_URL) as conn:
        register_vector(conn)

        with conn.cursor() as cur:
            # Retrieve all embedded policies belonging to this plan.
            cur.execute(
                sql,
                (embedding, policy_plan_id, embedding, 100),
            )
            rows = cur.fetchall()

    # Preserve direct semantic matches while including
    # relevant supporting policy documents.
    supporting_keywords = (
        "provider network",
        "prior authorisation",
        "prior authorization",
    )

    direct_rows = []
    supporting_rows = []
    other_rows = []

    for row in rows:
        title = row[1].lower()

        if any(keyword in title for keyword in supporting_keywords):
            supporting_rows.append(row)
        else:
            other_rows.append(row)

    # Keep the highest-ranked procedure-specific candidate.
    if other_rows:
        direct_rows.append(other_rows[0])

    # Add supporting policies before unrelated semantic matches.
    selected = direct_rows + supporting_rows

    # Fill remaining slots with other semantic matches.
    selected_ids = {row[2] for row in selected}

    for row in other_rows:
        if row[2] not in selected_ids:
            selected.append(row)
            selected_ids.add(row[2])

        if len(selected) >= limit:
            break

    return selected[:limit]



def main():
    claim_id = sys.argv[1] if len(sys.argv) > 1 else "CLM-00434"

    print("\n" + "=" * 65)
    print("CLAIMGRAPH AI - COMBINED CLAIM INVESTIGATION")
    print("=" * 65)

    claims = investigate_claim(claim_id)

    if not claims:
        print(f"No claim found for {claim_id}")
        return

    claim = claims[0]

    print("\n[1] CLAIM INFORMATION")
    print("-" * 45)

    fields = [
        ("Claim ID", "claim_id"),
        ("Member ID", "member_id"),
        ("Insurance Plan", "insurance_plan"),
        ("Plan ID", "plan_id"),
        ("Provider", "provider"),
        ("Procedure", "procedure"),
        ("Claim Status", "claim_status"),
        ("Billed Amount (USD)", "billed_amount"),
        ("Service Date", "service_date"),
    ]

    for label, key in fields:
        print(f"{label}: {claim.get(key, 'Not available')}")

    plan_id = claim.get("plan_id")
    policy_plan_id = PLAN_MAPPING.get(plan_id)

    print("\n[2] POLICY IDENTIFICATION")
    print("-" * 45)

    if not policy_plan_id:
        print(f"No verified policy mapping for plan {plan_id}")
        print("Flag: Manual policy identification required.")
        return

    print(f"Graph plan: {plan_id}")
    print(f"Policy plan: {policy_plan_id}")

    procedure = claim.get("procedure") or "medical service"

    question = (
        f"What coverage, prior authorisation, "
        f"provider network and cost-sharing rules "
        f"apply to {procedure}?"
    )

    print("\n[3] POLICY EVIDENCE")
    print("-" * 45)


    results = find_policy_evidence(
        question,
        policy_plan_id,
    )

    if not results:
        print("No matching policy evidence found.")
        print("Flag: Human investigation required.")
        return

    print("\n[4] EVIDENCE VALIDATION")
    print("-" * 45)

    direct_count = 0
    supporting_count = 0
    unrelated_count = 0
    evidence_records = []

    for index, row in enumerate(results, start=1):
        (
            document_id,
            title,
            chunk_id,
            policy_text,
            score,
            policy_plan,
            effective_date,
        ) = row

        validation = validate_policy(
            claim_procedure=claim["procedure"],
            claim_plan_id=claim["plan_id"],
            service_date=claim["service_date"],
            policy_title=title,
            policy_plan_id=policy_plan,
            effective_date=effective_date,
        )

        # Distinguish supporting network policies
        # from procedure-specific coverage policies.


        policy_category = classify_policy(
            claim["procedure"],
            document_id,
        )


        # Check whether a procedure-specific policy applies
        # to the procedure being investigated.
        procedure_name = (claim.get("procedure") or "").lower()
        policy_content = (title + " " + policy_text).lower()

        acl_specific_policy = (
            "acl reconstruction" in policy_content
            and "acl reconstruction" not in procedure_name
        )

        if not validation["plan_match"]:
            classification = "PLAN MISMATCH"
            unrelated_count += 1

        elif policy_category == "UNKNOWN":
            classification = "UNKNOWN POLICY APPLICABILITY"
            unrelated_count += 1

        elif policy_category == "UNRELATED" or acl_specific_policy:
            classification = "NOT DIRECTLY RELEVANT"
            unrelated_count += 1

        elif not validation["date_match"]:
            classification = "DATE UNVERIFIED"
            unrelated_count += 1

        elif policy_category == "SUPPORTING":
            classification = "SUPPORTING EVIDENCE"
            supporting_count += 1

        elif not validation["procedure_match"]:
            classification = "PROCEDURE APPLICABILITY UNVERIFIED"
            unrelated_count += 1

        else:
            classification = "DIRECTLY RELEVANT"
            direct_count += 1




        print(f"\nEvidence {index}")
        print(f"Policy: {title}")
        print(f"Document: {document_id}")
        print(f"Chunk: {chunk_id}")
        print(f"Similarity: {score:.3f}")
        print(f"Policy plan: {policy_plan}")
        print(f"Effective date: {effective_date}")

        print(
            "Plan match:",
            "PASS" if validation["plan_match"] else "FAIL",
        )
        print(
            "Date match:",
            "PASS" if validation["date_match"] else "FAIL",
        )
        print(
            "Procedure match:",
            "PASS" if validation["procedure_match"] else "FAIL",
        )

        evidence_records.append({
            "document_id": document_id,
            "title": title,
            "chunk_id": chunk_id,
            "policy_text": policy_text,
            "similarity": round(float(score), 3),
            "plan_id": policy_plan,
            "effective_date": (
                effective_date.isoformat()
                if effective_date is not None
                else None
            ),
            "plan_match": validation["plan_match"],
            "date_match": validation["date_match"],
            "structured_category": policy_category,
            "classification": classification,
            "reasons": validation["reasons"],
        })
        print(f"Structured category: {policy_category}")
        print(f"Classification: {classification}")
        print(f"Policy text: {policy_text}")

    print("\n[5] INVESTIGATION SUMMARY")
    print("-" * 45)

    print(f"Directly relevant policies: {direct_count}")
    print(f"Supporting policies: {supporting_count}")
    print(f"Other / unverified policies: {unrelated_count}")
    print("Coverage determination: NOT YET VERIFIED")
    print("Next action: Human review of applicable policy rules.")

    print("\n[6] EVIDENCE SUFFICIENCY")
    print("-" * 45)

    procedure_category = PROCEDURE_CATEGORIES.get(
        claim["procedure"]
    )

    # No verification records have been connected yet.
    # Unknown values must never be assumed to be True.
    claim_evidence = load_claim_evidence(claim_id)

    # Verify available claim-level evidence records.
    # Empty records must remain MISSING, not VERIFIED.
    print("DEBUG service date:", repr(claim.get("service_date")))
    print("DEBUG claim:", claim)
    claim_verification = verify_claim_evidence(
    claim_id=claim_id,
    service_date=str(claim["service_date"]),
    evidence=claim_evidence,
)

    print("\nClaim-level evidence verification:")
    for check, result in claim_verification["checks"].items():
        print(f"  {check}: {result['status']}")



    verified_statuses = {
        check: result["status"] == "VERIFIED"
        for check, result in claim_verification["checks"].items()
    }

    verified_statuses = {
    check: (
        True
        if result["status"] == "VERIFIED"
        else False
        if result["status"] == "FAILED"
        else None
    )
    for check, result in claim_verification["checks"].items()
}
    sufficiency = assess_evidence_sufficiency(
        procedure_category,
        verified_statuses,
    )

    print(f"Procedure category: {procedure_category}")
    print(f"Evidence status: {sufficiency['status']}")

    print("\nVerified evidence:")
    for item in sufficiency["verified_evidence"]:
        print(f"  [PASS] {item}")

    print("\nMissing evidence:")
    for item in sufficiency["missing_evidence"]:
        print(f"  [MISSING] {item}")

    print("\nFailed evidence:")
    for item in sufficiency["failed_evidence"]:
        print(f"  [FAILED] {item}")


    if sufficiency["status"] != "EVIDENCE_COMPLETE":
        print("\nRecommendation: HUMAN REVIEW REQUIRED")
    else:
        print("\nRecommendation: Evidence checklist complete.")
        print("Coverage decision still requires policy evaluation.")

    print("\n[7] STRUCTURED INVESTIGATION REPORT")
    print("-" * 45)

    policy_summary = {
        "direct": direct_count,
        "supporting": supporting_count,
        "other": unrelated_count,
        "evidence": evidence_records,
    }

    # Verify stored claim-level evidence.
    print("\n[CLAIM EVIDENCE VERIFICATION]")
    print("-" * 45)

    evidence_verification = None

    try:
        stored_evidence = load_claim_evidence(claim_id)

        evidence_verification = verify_claim_evidence(
            claim_id=claim_id,
            service_date=str(claim["service_date"]),
            evidence=stored_evidence,
        )

        for evidence_type, result in evidence_verification["checks"].items():
            print(
                f"{evidence_type}: {result['status']}"
            )

    except Exception as exc:
        print(
            "Claim evidence verification unavailable: "
            f"{type(exc).__name__}: {exc}"
        )
        print("Human review remains required.")


    report = build_investigation_report(
    claim_id=claim_id,
    procedure=claim["procedure"],
    plan_id=claim["plan_id"],
    policy_summary=policy_summary,
    sufficiency=sufficiency,
    evidence_verification=evidence_verification,
)

    filename = f"investigation_{claim_id}.json"

    save_investigation_report(report, filename)

    # Generate a human-readable explanation
    explanation = generate_explanation(report)

    # Save the explanation as a text report
    text_filename = f"investigation_{claim_id}.txt"

    with open(text_filename, "w", encoding="utf-8") as file:
        file.write(explanation)

    print(f"Explanation saved: {text_filename}")
    print(f"Report saved: {filename}")
    print(f"Coverage determination: {report['coverage_determination']}")
    print(f"Human review required: {report['human_review_required']}")

    print("\n[8] AI-GENERATED EXPLANATION")
    print("-" * 45)

    try:
        ai_explanation = generate_ai_explanation(report)

        ai_filename = f"investigation_{claim_id}_ai.txt"

        with open(ai_filename, "w", encoding="utf-8") as file:
            file.write(ai_explanation)

        print(f"AI explanation saved: {ai_filename}")

    except Exception as exc:
        print(f"AI explanation unavailable: {type(exc).__name__}: {exc}")
        print("Deterministic investigation report remains available.")


    print("\n[9] PATIENT-FRIENDLY EXPLANATION")
    print("-" * 45)

    try:
        patient_explanation = generate_patient_explanation(report)
        import re

        patient_explanation = re.sub(
        r"\s+under fictional insurance plan PLN-\d+",
        "",
        patient_explanation,
        flags=re.IGNORECASE,
    )
        patient_filename = f"investigation_{claim_id}_patient.txt"

        with open(patient_filename, "w", encoding="utf-8") as file:
            file.write(patient_explanation)

        print(f"Patient explanation saved: {patient_filename}")

    except Exception as exc:
        print(
            "Patient explanation unavailable: "
            f"{type(exc).__name__}: {exc}"
        )
        print("Structured investigation report remains available.")
        print("\nInvestigation completed.")
if __name__ == "__main__":
    main()
