from claimgraph.generate import generate
from claimgraph.validate import validate


def test_reproducible_and_valid(tmp_path):
    first = tmp_path / "first"
    second = tmp_path / "second"
    generate(first, seed=42, members=20, claims=50)
    generate(second, seed=42, members=20, claims=50)
    assert validate(first)["claims"] == 50
    for name in ("plans", "procedures", "providers", "members", "claims"):
        assert (first / f"{name}.csv").read_bytes() == (second / f"{name}.csv").read_bytes()
