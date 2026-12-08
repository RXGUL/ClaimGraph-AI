
"""PostgreSQL storage for synthetic claim-level evidence."""

import os
import psycopg

REQUIRED_CHECKS = (
    "member_eligibility",
    "medical_necessity",
    "provider_network",
    "prior_authorisation",
)


def get_database_url():
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL is not configured.")
    return url


def initialise_evidence_store():
    """Create evidence and audit tables without deleting existing data."""

    with psycopg.connect(get_database_url()) as conn:
        with conn.cursor() as cur:

            # Existing claim evidence table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS claim_evidence (
                    claim_id TEXT NOT NULL,
                    evidence_type TEXT NOT NULL,
                    service_date DATE NOT NULL,
                    verified BOOLEAN NOT NULL DEFAULT FALSE,
                    updated_at TIMESTAMPTZ NOT NULL
                        DEFAULT CURRENT_TIMESTAMP,
                    PRIMARY KEY (claim_id, evidence_type),
                    CHECK (evidence_type IN (
                        'member_eligibility',
                        'medical_necessity',
                        'provider_network',
                        'prior_authorisation'
                    ))
                )
            """)

            # New evidence audit history table
            cur.execute("""
                CREATE TABLE IF NOT EXISTS claim_evidence_audit (
                    audit_id BIGSERIAL PRIMARY KEY,
                    claim_id TEXT NOT NULL,
                    evidence_type TEXT NOT NULL,
                    service_date DATE NOT NULL,
                    previous_verified BOOLEAN,
                    new_verified BOOLEAN NOT NULL,
                    changed_at TIMESTAMPTZ NOT NULL
                        DEFAULT CURRENT_TIMESTAMP
                )
            """)


def load_claim_evidence(claim_id):
    """Load structured evidence for a specific claim."""

    evidence = {}

    with psycopg.connect(get_database_url()) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT evidence_type, claim_id, service_date, verified
                FROM claim_evidence
                WHERE claim_id = %s
            """, (claim_id,))

            for evidence_type, stored_claim_id, service_date, verified in cur:
                evidence[evidence_type] = {
                    "claim_id": stored_claim_id,
                    "service_date": service_date.isoformat(),
                    "verified": verified,
                }

    return evidence

def save_claim_evidence(claim_id, evidence_type, service_date, verified=False):
    """Insert or update evidence and preserve an audit trail."""

    if evidence_type not in REQUIRED_CHECKS:
        raise ValueError("Invalid evidence type.")

    if not isinstance(verified, bool):
        raise ValueError("Verified must be a boolean.")

    with psycopg.connect(get_database_url()) as conn:
        with conn.cursor() as cur:

            # Lock the existing record before updating it.
            cur.execute("""
                SELECT verified
                FROM claim_evidence
                WHERE claim_id = %s AND evidence_type = %s
                FOR UPDATE
            """, (claim_id, evidence_type))

            previous = cur.fetchone()
            previous_verified = previous[0] if previous else None

            # Insert or update the current evidence.
            cur.execute("""
                INSERT INTO claim_evidence (
                    claim_id,
                    evidence_type,
                    service_date,
                    verified
                )
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (claim_id, evidence_type)
                DO UPDATE SET
                    service_date = EXCLUDED.service_date,
                    verified = EXCLUDED.verified,
                    updated_at = CURRENT_TIMESTAMP
            """, (
                claim_id,
                evidence_type,
                service_date,
                verified,
            ))

            # Record the change in the audit table.
            cur.execute("""
                INSERT INTO claim_evidence_audit (
                    claim_id,
                    evidence_type,
                    service_date,
                    previous_verified,
                    new_verified
                )
                VALUES (%s, %s, %s, %s, %s)
            """, (
                claim_id,
                evidence_type,
                service_date,
                previous_verified,
                verified,
            ))