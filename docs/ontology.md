# Phase 1 ontology (implemented subset)

Nodes: Member, Plan, Claim, Provider, Procedure.
Relationships: (Member)-[:ENROLLED_IN]->(Plan), (Member)-[:HAS_CLAIM]->(Claim), (Claim)-[:SUBMITTED_BY]->(Provider), (Claim)-[:CONTAINS_PROCEDURE]->(Procedure).

Future schema: Diagnosis, CoverageRule, Authorisation, MedicalEvent, EOB, Bill, Document, Chunk; date-aware rule relationships and evidence provenance.

**Scope:** This first synthetic dataset is structurally valid but does not model actual insurance coverage, adjudication, cost-sharing, or medical coding. Never interpret a generated claim amount as a patient liability.
