
import os
import sys
import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

DATABASE_URL = os.environ["DATABASE_URL"]

model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2"
)

question = (
    " ".join(sys.argv[1:])
    or "Does my insurance cover ACL reconstruction surgery?"
)

question_vector = model.encode(
    question,
    normalize_embeddings=True
)

with psycopg.connect(DATABASE_URL) as conn:
    register_vector(conn)

    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT
                d.title,
                c.chunk_text,
                1 - (c.embedding <=> %s) AS similarity
            FROM policy_chunks c
            JOIN policy_documents d
              ON c.document_id = d.document_id
            WHERE c.embedding IS NOT NULL
            ORDER BY c.embedding <=> %s
            LIMIT 3
            """,
            (question_vector, question_vector)
        )

        results = cur.fetchall()

print(f"\nQuestion: {question}\n")

for title, text, score in results:
    print(f"Policy: {title}")
    print(f"Similarity: {score:.3f}")
    print(f"Evidence: {text}\n")

if not results:
    print("No embedded policy documents found.")
