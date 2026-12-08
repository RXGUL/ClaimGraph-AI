
"""Retrieve insurance evidence using Neo4j and pgvector."""

import os
import sys

import psycopg
from neo4j import GraphDatabase
from pgvector.psycopg import register_vector
from sentence_transformers import SentenceTransformer

DATABASE_URL = os.environ["DATABASE_URL"]

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.environ["NEO4J_PASSWORD"]

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"


def get_member_plan(member_id):
    """Find a member's insurance plan using Neo4j."""
    with GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USER, NEO4J_PASSWORD),
    ) as driver:
        with driver.session() as session:
            record = session.run(
                """
                MATCH (m:Member {member_id: $member_id})
                      -[:ENROLLED_IN]->(p:Plan)
                RETURN p.plan_id AS plan_id,
                       p.name AS plan_name
                """,
                member_id=member_id,
            ).single()

            if record is None:
                return None

            return {
                "plan_id": record["plan_id"],
                "plan_name": record["plan_name"],
            }


def get_plan_policies(plan_id):
    """Find documents linked to an insurance plan in Neo4j."""
    with GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USER, NEO4J_PASSWORD),
    ) as driver:
        with driver.session() as session:
            records = session.run(
                """
                MATCH (p:Plan {plan_id: $plan_id})
                      -[:HAS_POLICY]->(d:PolicyDocument)
                RETURN d.document_id AS document_id
                """,
                plan_id=plan_id,
            )
            return [r["document_id"] for r in records]


def search_policy_chunks(question, document_ids, plan_id):
    """Search only policy chunks allowed by the graph."""
    if not document_ids:
        return []

    model = SentenceTransformer(MODEL_NAME)
    question_vector = model.encode(
        question, normalize_embeddings=True
    )

    with psycopg.connect(DATABASE_URL) as conn:
        register_vector(conn)

        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT
                    d.document_id,
                    d.title,
                    c.chunk_id,
                    c.chunk_text,
                    1 - (c.embedding <=> %s) AS similarity
                FROM policy_chunks c
                JOIN policy_documents d
                    ON c.document_id = d.document_id
                WHERE d.document_id = ANY(%s)
                  AND d.plan_id = %s
                  AND c.embedding IS NOT NULL
                ORDER BY c.embedding <=> %s
                LIMIT 3
                """,
                (
                question_vector,
                document_ids,
                plan_id,
                question_vector,
                ),
            )
            return cur.fetchall()



if __name__ == "__main__":
    member_id = "MBR-0001"

    question = (
        " ".join(sys.argv[1:])
        or "Does my insurance cover ACL surgery?"
    )

    member_plan = get_member_plan(member_id)

    if member_plan is None:
        print(f"No insurance plan found for {member_id}.")
        sys.exit(1)

    plan_id = member_plan["plan_id"]

    print(f"\nMember: {member_id}")
    print(f"Insurance plan: {member_plan['plan_name']}")
    print(f"Plan ID: {plan_id}")

    document_ids = get_plan_policies(plan_id)

    print(f"Linked policies: {len(document_ids)}")

    results = search_policy_chunks(
        question,
        document_ids,
        plan_id,
    )

    print(f"\nQuestion: {question}\n")

    if not results:
        print("No matching policy evidence found.")

    for document_id, title, chunk_id, text, score in results:
        print(f"Policy: {title}")
        print(f"Document: {document_id}")
        print(f"Chunk: {chunk_id}")
        print(f"Similarity: {score:.3f}")
        print(f"Evidence: {text}\n")
