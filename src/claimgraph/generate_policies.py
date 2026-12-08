
"""Generate and ingest fictional healthcare insurance policies."""

import os
import psycopg

DATABASE_URL = os.environ["DATABASE_URL"]

PLAN_ID = "PLAN001"

policies = [
    {
        "id": "POL002",
        "title": "ACL Reconstruction Coverage",
        "text": (
            "Under fictional plan PLAN001, ACL reconstruction surgery "
            "is eligible for coverage when medical necessity is "
            "documented. Coverage requires active enrolment on the "
            "service date. The member's deductible and coinsurance "
            "may apply. Coverage is not a guarantee of payment."
        ),
    },
    {
        "id": "POL003",
        "title": "Prior Authorisation Requirements",
        "text": (
            "Under fictional plan PLAN001, elective ACL reconstruction "
            "requires prior authorisation before the procedure. "
            "The insurer reviews the diagnosis, clinical documentation "
            "and requested procedure. Missing authorisation must be "
            "flagged for investigation rather than treated as "
            "an automatic claim denial."
        ),
    },
    {
        "id": "POL004",
        "title": "MRI and Diagnostic Imaging Coverage",
        "text": (
            "Under fictional plan PLAN001, medically necessary MRI "
            "scans and diagnostic imaging may be covered when "
            "ordered by an eligible clinician. Certain imaging "
            "services require prior authorisation. Member cost "
            "sharing depends on network status and plan benefits."
        ),
    },
    {
        "id": "POL005",
        "title": "Provider Network Coverage",
        "text": (
            "Under fictional plan PLAN001, participating providers "
            "have contracted reimbursement arrangements. "
            "Out-of-network providers may result in higher patient "
            "cost sharing, subject to applicable plan terms and "
            "legal protections. Provider participation must be "
            "verified for the date of service."
        ),
    },
    {
        "id": "POL006",
        "title": "Deductibles, Copays and Coinsurance",
        "text": (
            "Under fictional plan PLAN001, a deductible is the amount "
            "the member pays for covered services before certain "
            "plan payments begin. A copay is a fixed payment for "
            "a covered service. Coinsurance is a percentage of the "
            "applicable allowed amount. Patient responsibility "
            "depends on benefit rules and accumulated cost sharing."
        ),
    },
    {
        "id": "POL007",
        "title": "Claim Denials and Appeals",
        "text": (
            "Under fictional plan PLAN001, a claim may require review "
            "because of eligibility, coding, authorisation or "
            "documentation issues. Members may request an explanation "
            "and use the applicable appeal process. Appeal deadlines "
            "and required documents depend on the plan and notice."
        ),
    },
]

with psycopg.connect(DATABASE_URL) as conn:
    with conn.cursor() as cur:
        for policy in policies:
            document_id = policy["id"]
            chunk_id = f"CHUNK_{document_id}"

            cur.execute(
                """
                INSERT INTO policy_documents
                    (document_id, plan_id, title)
                VALUES (%s, %s, %s)
                ON CONFLICT (document_id)
                DO UPDATE SET
                    plan_id = EXCLUDED.plan_id,
                    title = EXCLUDED.title
                """,
                (document_id, PLAN_ID, policy["title"]),
            )

            cur.execute(
                """
                INSERT INTO policy_chunks
                    (chunk_id, document_id, chunk_text)
                VALUES (%s, %s, %s)
                ON CONFLICT (chunk_id)
                DO UPDATE SET
                    chunk_text = EXCLUDED.chunk_text,
                    embedding = NULL
                """,
                (chunk_id, document_id, policy["text"]),
            )

            print(f"Stored: {document_id} - {policy['title']}")

print(f"\nSuccessfully stored {len(policies)} policies!")
