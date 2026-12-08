
import os
import psycopg

POLICY_ID = "POL008"
CHUNK_ID = "CHUNK_POL008"
PLAN_ID = "PLN-001"

POLICY_TITLE = "Outpatient Therapy Coverage Policy"

POLICY_TEXT = """
Under fictional insurance plan PLN-001, outpatient therapy
sessions may be covered when medically necessary and
performed by an eligible healthcare provider.

Coverage depends on the member's active eligibility,
provider network participation, applicable benefit limits,
and the clinical purpose of the therapy.

Some therapy services may require prior authorisation.
Authorisation requirements must be checked against the
specific procedure and date of service.

A claim marked for review must not be automatically denied.
If eligibility, medical necessity, network participation,
or authorisation information is missing, the claim should
be referred for human investigation.
""".strip()



def main():
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        with conn.cursor() as cur:
            # Check whether the policy already exists.
            cur.execute(
                """
                SELECT document_id
                FROM policy_documents
                WHERE document_id = %s
                """,
                (POLICY_ID,),
            )

            if cur.fetchone():
                print(f"Policy {POLICY_ID} already exists.")
                return

            # Insert the policy document.
            cur.execute(
                """
                INSERT INTO policy_documents
                    (document_id, plan_id, title,
                     effective_date, source_file)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    POLICY_ID,
                    PLAN_ID,
                    POLICY_TITLE,
                    "2026-01-01",
                    "synthetic_outpatient_therapy_policy.txt",
                ),
            )

            # Insert the policy text as a chunk.
            cur.execute(
                """
                INSERT INTO policy_chunks
                    (chunk_id, document_id, chunk_text)
                VALUES (%s, %s, %s)
                """,
                (CHUNK_ID, POLICY_ID, POLICY_TEXT),
            )

        conn.commit()

    print("Therapy policy inserted successfully.")
    print(f"Document: {POLICY_ID}")
    print(f"Chunk: {CHUNK_ID}")
    print(f"Plan: {PLAN_ID}")


if __name__ == "__main__":
    main()
