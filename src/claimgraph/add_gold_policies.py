
from datetime import date
import os

import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

POLICIES = [
    (
        "POL009",
        "Gold Outpatient Therapy Coverage",
        "Under synthetic Example Gold plan PLN-002, outpatient "
        "therapy may be covered when medically necessary. "
        "Member eligibility, provider participation, benefit "
        "limits and any prior authorisation must be verified."
    ),
    (
        "POL010",
        "Gold Provider Network Coverage",
        "Under synthetic Example Gold plan PLN-002, provider "
        "network participation must be checked for the date "
        "of service. Network status is not established solely "
        "by identifying the provider."
    ),
    (
        "POL011",
        "Gold Diagnostic Imaging Coverage",
        "Under synthetic Example Gold plan PLN-002, diagnostic "
        "imaging may be covered when clinically indicated, "
        "subject to eligibility, network and authorisation rules."
    ),
    (
        "POL012",
        "Gold Outpatient Surgery Coverage",
        "Under synthetic Example Gold plan PLN-002, outpatient "
        "surgery may be covered when medically necessary, "
        "subject to eligibility, network and authorisation rules."
    ),
    (
        "POL013",
        "Gold Prior Authorisation Requirements",
        "Under synthetic Example Gold plan PLN-002, certain "
        "services may require prior authorisation. Whether "
        "authorisation is required and obtained must be "
        "verified for the specific procedure."
    ),
]


def main():
    database_url = os.environ.get("DATABASE_URL")

    if not database_url:
        raise RuntimeError("DATABASE_URL is not set.")

    model = SentenceTransformer("all-MiniLM-L6-v2")

    with psycopg.connect(database_url) as conn:
        register_vector(conn)

        with conn.cursor() as cur:
            for document_id, title, content in POLICIES:
                chunk_id = f"CHUNK_{document_id}"
                embedding = model.encode(content).tolist()

                cur.execute(
                    """
                    INSERT INTO policy_documents
                        (document_id, plan_id, title,
                         effective_date, source_file)
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (document_id)
                    DO UPDATE SET
                        plan_id = EXCLUDED.plan_id,
                        title = EXCLUDED.title,
                        effective_date = EXCLUDED.effective_date,
                        source_file = EXCLUDED.source_file
                    """,
                    (
                        document_id,
                        "PLN-002",
                        title,
                        date(2026, 1, 1),
                        "synthetic_gold_policies",
                    ),
                )

                cur.execute(
                    """
                    INSERT INTO policy_chunks
                        (chunk_id, document_id,
                         chunk_text, embedding)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (chunk_id)
                    DO UPDATE SET
                        document_id = EXCLUDED.document_id,
                        chunk_text = EXCLUDED.chunk_text,
                        embedding = EXCLUDED.embedding
                    """,
                    (
                        chunk_id,
                        document_id,
                        content,
                        embedding,
                    ),
                )

                print(f"Saved {document_id}: {title}")

        conn.commit()

    print("Example Gold policies successfully ingested.")


if __name__ == "__main__":
    main()
