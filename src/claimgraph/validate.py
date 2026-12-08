"""Validate CSV relationships and unique identifiers."""
import csv
from pathlib import Path


def read(path):
    with path.open(newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def validate(folder: Path):
    tables = {name: read(folder / f"{name}.csv") for name in ("plans", "procedures", "providers", "members", "claims")}
    ids = {}
    for name, key in (("plans", "plan_id"), ("procedures", "procedure_id"), ("providers", "provider_id"), ("members", "member_id"), ("claims", "claim_id")):
        values = [r[key] for r in tables[name]]
        assert all(values), f"Missing {key}"
        assert len(values) == len(set(values)), f"Duplicate {key}"
        ids[name] = set(values)
    for member in tables["members"]:
        assert member["plan_id"] in ids["plans"], "Member references missing plan"
    for claim in tables["claims"]:
        for field, table in (("member_id", "members"), ("provider_id", "providers"), ("procedure_id", "procedures")):
            assert claim[field] in ids[table], f"Claim references missing {table}"
        assert float(claim["billed_amount_usd"]) >= 0
    return {name: len(rows) for name, rows in tables.items()}
