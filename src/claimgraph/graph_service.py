
import os
from neo4j import GraphDatabase


def get_claim_graph(claim_id: str):
    """Retrieve a claim and its directly connected Neo4j entities."""

    uri = os.getenv("NEO4J_URI", "bolt://localhost:7687")
    user = os.getenv("NEO4J_USER", "neo4j")
    password = os.getenv("NEO4J_PASSWORD")

    if not password:
        raise RuntimeError("NEO4J_PASSWORD is not configured.")

    query = """
    MATCH (c {claim_id: $claim_id})
    MATCH (c)-[r]-(connected)
    RETURN c, r, connected
    LIMIT 100
    """

    nodes = {}
    links = []

    with GraphDatabase.driver(
        uri,
        auth=(user, password),
    ) as driver:
        with driver.session() as session:
            records = session.run(query, claim_id=claim_id)

            for record in records:
                claim = record["c"]
                connected = record["connected"]
                relationship = record["r"]

                for node in [claim, connected]:
                    node_id = str(node.element_id)

                    if node_id not in nodes:
                        properties = dict(node)

                        label = (
                            properties.get("claim_id")
                            or properties.get("member_id")
                            or properties.get("provider_id")
                            or properties.get("plan_id")
                            or properties.get("procedure_code")
                            or properties.get("name")
                            or properties.get("title")
                            or next(iter(node.labels), "Entity")
                        )

                        nodes[node_id] = {
                            "id": node_id,
                            "label": str(label),
                            "type": next(
                                iter(node.labels),
                                "Entity",
                            ),
                            "properties": properties,
                        }

                links.append({
                    "source": str(relationship.start_node.element_id),
                    "target": str(relationship.end_node.element_id),
                    "type": relationship.type,
                })

    return {
        "claim_id": claim_id,
        "nodes": list(nodes.values()),
        "links": links,
    }
