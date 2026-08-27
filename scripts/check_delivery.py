from __future__ import annotations

from pathlib import Path

REQUIRED = (
    "README.md",
    "SPEC.md",
    "PLAN.md",
    "SPEC_PROCESS.md",
    "AGENT_LOG.md",
    "REFLECTION.md",
    "Dockerfile",
    "Makefile",
    ".gitignore",
    ".gitlab-ci.yml",
    "pyproject.toml",
    "src/gateloop/engine.py",
    "src/gateloop/guardrails.py",
    "src/gateloop/feedback.py",
    "src/gateloop/memory.py",
    "src/gateloop/web/index.html",
    "tests/test_engine.py",
    "docs/REVIEW.md",
    "docs/DEPLOYMENT.md",
)


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    missing = [item for item in REQUIRED if not (root / item).is_file()]
    if missing:
        print("Missing delivery files:")
        print("\n".join(f"- {item}" for item in missing))
        return 1
    test_count = sum(
        1
        for path in (root / "tests").glob("test_*.py")
        for line in path.read_text().splitlines()
        if line.startswith("def test_")
    )
    print(f"Delivery structure OK: {len(REQUIRED)} required files; {test_count} test functions.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
