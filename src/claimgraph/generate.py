"""Generate reproducible fictional healthcare claims. No real patient data."""
import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path


def write_csv(path, fieldnames, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def generate(output: Path, seed: int = 42, members: int = 100, claims: int = 500):
    rng = random.Random(seed)
    plans = [
        {"plan_id": "PLN-001", "name": "Example Silver", "effective_from": "2026-01-01"},
        {"plan_id": "PLN-002", "name": "Example Gold", "effective_from": "2026-01-01"},
    ]
    procedures = [
        {"procedure_id": "PROC-001", "description": "Synthetic imaging procedure"},
        {"procedure_id": "PROC-002", "description": "Synthetic outpatient surgery"},
        {"procedure_id": "PROC-003", "description": "Synthetic therapy session"},
    ]
    providers = [{"provider_id": f"PRV-{i:03d}", "name": f"Fictional Provider {i}"} for i in range(1, 11)]
    member_rows = [{"member_id": f"MBR-{i:04d}", "plan_id": rng.choice(plans)["plan_id"]} for i in range(1, members + 1)]
    claim_rows = []
    start = date(2026, 1, 1)
    for i in range(1, claims + 1):
        claim_rows.append({
            "claim_id": f"CLM-{i:05d}",
            "member_id": rng.choice(member_rows)["member_id"],
            "provider_id": rng.choice(providers)["provider_id"],
            "procedure_id": rng.choice(procedures)["procedure_id"],
            "service_date": (start + timedelta(days=rng.randrange(270))).isoformat(),
            "billed_amount_usd": f"{rng.uniform(100, 5000):.2f}",
            "status": rng.choice(["submitted", "processed", "review"]),
        })
    for filename, columns, rows in [
        ("plans.csv", ["plan_id", "name", "effective_from"], plans),
        ("procedures.csv", ["procedure_id", "description"], procedures),
        ("providers.csv", ["provider_id", "name"], providers),
        ("members.csv", ["member_id", "plan_id"], member_rows),
        ("claims.csv", ["claim_id", "member_id", "provider_id", "procedure_id", "service_date", "billed_amount_usd", "status"], claim_rows),
    ]:
        write_csv(output / filename, columns, rows)
    return {"members": len(member_rows), "claims": len(claim_rows)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=Path("data/synthetic"))
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--members", type=int, default=100)
    parser.add_argument("--claims", type=int, default=500)
    args = parser.parse_args()
    print(generate(args.output, args.seed, args.members, args.claims))


if __name__ == "__main__":
    main()
