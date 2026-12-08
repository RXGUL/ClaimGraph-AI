
"""Link PostgreSQL policy documents to Neo4j insurance plans."""

import os
import psycopg
from neo4j import GraphDatabase

DATABASE_URL = os.environ["DATABASE_URL"]

NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.environ["NEO4J_PASSWORD"]

with psycopg.connect(DATABASE_URL) as conn:
    with conn.cursor() as cur:
        cur.execute("""
            SELECT document_id, plan_id, title
            FROM policy_documents
            ORDER BY document_id
        """)
        policies = cur.fetchall()

driver = GraphDatabase.driver(
    NEO4J_URI,
    auth=(NEO4J_USER, NEO4J_PASSWORD)
)

try:
    driver.verify_connectivity()

    with driver.session() as session:
        for document_id, plan_id, title in policies:
            result = session.run(
                """
                MATCH (p:Plan {plan_id: $plan_id})
                MERGE (d:PolicyDocument {
                    document_id: $document_id
                })
                SET d.title = $title,
                    d.plan_id = $plan_id
                MERGE (p)-[:HAS_POLICY]->(d)
                RETURN d.document_id AS linked_id
                """,
                plan_id=plan_id,
                document_id=document_id,
                title=title
            ).single()

            if result:
                print(f"Linked: {document_id} -> {plan_id}")
            else:
                print(f"WARNING: Plan {plan_id} not found")

finally:
    driver.close()

print("Policy graph integration finished!")
