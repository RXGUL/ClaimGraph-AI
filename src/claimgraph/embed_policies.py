
import os
import psycopg
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

DATABASE_URL = os.environ["DATABASE_URL"]

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

print("Loading embedding model...")
model = SentenceTransformer(MODEL_NAME)

with psycopg.connect(DATABASE_URL) as conn:
    register_vector(conn)

    with conn.cursor() as cur:
        cur.execute("""
            SELECT chunk_id, chunk_text
            FROM policy_chunks
            ORDER BY chunk_id
        """)
        chunks = cur.fetchall()

        for chunk_id, chunk_text in chunks:
            embedding = model.encode(
                chunk_text,
                normalize_embeddings=True
            )

            cur.execute("""
                UPDATE policy_chunks
                SET embedding = %s
                WHERE chunk_id = %s
            """, (embedding, chunk_id))

            print(f"Embedded: {chunk_id}")

print(f"Successfully embedded {len(chunks)} policy chunks!")
