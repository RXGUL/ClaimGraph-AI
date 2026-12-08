"""Idempotently load synthetic records into Neo4j using MERGE."""
import os
from pathlib import Path
from neo4j import GraphDatabase
from claimgraph.validate import read, validate


def load(folder: Path):
    validate(folder)
    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.environ["NEO4J_PASSWORD"]
    driver = GraphDatabase.driver(uri, auth=(user, password))
    statements = [
        ("plans", "UNWIND $rows AS r MERGE (n:Plan {plan_id:r.plan_id}) SET n.name=r.name, n.effective_from=date(r.effective_from)"),
        ("procedures", "UNWIND $rows AS r MERGE (n:Procedure {procedure_id:r.procedure_id}) SET n.description=r.description"),
        ("providers", "UNWIND $rows AS r MERGE (n:Provider {provider_id:r.provider_id}) SET n.name=r.name"),
        ("members", "UNWIND $rows AS r MERGE (m:Member {member_id:r.member_id}) WITH m,r MATCH (p:Plan {plan_id:r.plan_id}) MERGE (m)-[:ENROLLED_IN]->(p)"),
        ("claims", "UNWIND $rows AS r MERGE (c:Claim {claim_id:r.claim_id}) SET c.service_date=date(r.service_date), c.billed_amount_usd=toFloat(r.billed_amount_usd), c.status=r.status WITH c,r MATCH (m:Member {member_id:r.member_id}) MATCH (p:Provider {provider_id:r.provider_id}) MATCH (pr:Procedure {procedure_id:r.procedure_id}) MERGE (m)-[:HAS_CLAIM]->(c) MERGE (c)-[:SUBMITTED_BY]->(p) MERGE (c)-[:CONTAINS_PROCEDURE]->(pr)"),
    ]
    constraints = [
        "CREATE CONSTRAINT plan_id_unique IF NOT EXISTS FOR (n:Plan) REQUIRE n.plan_id IS UNIQUE",
        "CREATE CONSTRAINT procedure_id_unique IF NOT EXISTS FOR (n:Procedure) REQUIRE n.procedure_id IS UNIQUE",
        "CREATE CONSTRAINT provider_id_unique IF NOT EXISTS FOR (n:Provider) REQUIRE n.provider_id IS UNIQUE",
        "CREATE CONSTRAINT member_id_unique IF NOT EXISTS FOR (n:Member) REQUIRE n.member_id IS UNIQUE",
        "CREATE CONSTRAINT claim_id_unique IF NOT EXISTS FOR (n:Claim) REQUIRE n.claim_id IS UNIQUE",
    ]
    with driver:
        driver.verify_connectivity()
        with driver.session() as session:
            for query in constraints:
                session.run(query).consume()
            for table, query in statements:
                session.run(query, rows=read(folder / f"{table}.csv")).consume()
    return True


if __name__ == "__main__":
    load(Path("data/synthetic"))
    print("Graph loaded successfully")
