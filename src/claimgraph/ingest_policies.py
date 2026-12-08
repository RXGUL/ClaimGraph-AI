import psycopg

DATABASE_URL = (
    "postgresql://claimgraph:claimgraph-local-dev"
    "@localhost:5432/claimgraph"
)

policy = {
    "document_id": "POL001",
    "plan_id": "PLAN001",
    "title": "Synthetic ACL Surgery Coverage Policy",
    "text": (
        "ACL reconstruction surgery is covered when medically "
        "necessary. Prior authorisation may be required depending "
        "on the member's plan. Applicable deductibles, copays "
        "and coinsurance determine patient responsibility."
    ),
}

with psycopg.connect(DATABASE_URL) as conn:
    with conn.cursor() as cur:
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
            (
                policy["document_id"],
                policy["plan_id"],
                policy["title"],
            ),
        )

        cur.execute(
            """
            INSERT INTO policy_chunks
                (chunk_id, document_id, chunk_text)
            VALUES (%s, %s, %s)
            ON CONFLICT (chunk_id)
            DO UPDATE SET
                chunk_text = EXCLUDED.chunk_text
            """,
            (
                "CHUNK001",
                policy["document_id"],
                policy["text"],
            ),
        )

print("Insurance policy ingested successfully!")