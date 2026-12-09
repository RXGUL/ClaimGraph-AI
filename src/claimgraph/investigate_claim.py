
import os
import sys
import json
from datetime import date, datetime
from neo4j import GraphDatabase


NEO4J_URI = os.getenv("NEO4J_URI", "bolt://localhost:7687")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")


QUERY = """
MATCH (m:Member)-[:HAS_CLAIM]->(c:Claim {claim_id: $claim_id})
OPTIONAL MATCH (m)-[:ENROLLED_IN]->(p:Plan)
OPTIONAL MATCH (c)-[:SUBMITTED_BY]->(provider:Provider)
OPTIONAL MATCH (c)-[:CONTAINS_PROCEDURE]->(proc:Procedure)
RETURN
    m.member_id AS member_id,
    c.claim_id AS claim_id,
    c.status AS claim_status,
    c.billed_amount_usd AS billed_amount,
    c.service_date AS service_date,
    p.plan_id AS plan_id,
    p.name AS insurance_plan,
    provider.name AS provider,
    proc.procedure_id AS procedure_id,
    proc.description AS procedure
"""


def serialise(value):
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    return str(value)



def investigate_claim(claim_id):
    if not NEO4J_PASSWORD:
        raise RuntimeError("NEO4J_PASSWORD is not set.")

    with GraphDatabase.driver(
        NEO4J_URI,
        auth=(NEO4J_USER, NEO4J_PASSWORD),
    ) as driver:

        driver.verify_connectivity()

        with driver.session(
            database=os.getenv("NEO4J_DATABASE", "neo4j")
        ) as session:
            records = session.run(QUERY, claim_id=claim_id)
            return [record.data() for record in records]



if __name__ == "__main__":
    claim_id = sys.argv[1] if len(sys.argv) > 1 else "CLM-00434"

    results = investigate_claim(claim_id)

    if not results:
        print(f"No claim found for {claim_id}")
    else:
        print("\nCLAIMGRAPH AI - CLAIM INVESTIGATION")
        print(json.dumps(results, indent=2, default=serialise))
