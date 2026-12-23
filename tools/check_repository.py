"""Check the AXON documentation and archived coverage record without external packages."""
from hashlib import sha256
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parents[1]
GUIDES = (
    "README.md", "README.es.md", "CONTRIBUTING.md", "docs/quickstart.md",
    "docs/science.md", "docs/science.es.md", "docs/validation.md",
    "pro/README.md", "pro/README.es.md", "pro/CHANGELOG.md", "pro/VALIDATION.md",
    "pro/docs/guide.md", "pro/docs/guide.es.md", "pro/AXON_Guia_beta_19.md",
)


def check_links(root, guides):
    count = 0
    errors = []
    for name in guides:
        source = root / name
        body = source.read_text(encoding="utf-8")
        for raw in re.findall(r"\]\(([^)\s]+)\)", body):
            link = urlsplit(raw)
            if link.scheme or link.netloc:
                continue
            count += 1
            path = (source.parent / unquote(link.path)).resolve() if link.path else source
            if not path.is_relative_to(root) or not path.exists():
                errors.append(f"{name}: missing local target {raw}")
                continue
            if link.fragment:
                target = path.read_text(encoding="utf-8")
                anchors = set(re.findall(r'<a\s+id="([^"]+)"', target))
                for heading in re.findall(r"^#{1,6}\s+(.+)$", target, re.MULTILINE):
                    anchors.add(re.sub(r"[^\w -]", "", heading.strip().lower()).replace(" ", "-"))
                if unquote(link.fragment) not in anchors:
                    errors.append(f"{name}: missing anchor {raw}")
    if errors:
        raise ValueError("\n".join(errors))
    return count


def check_reference(pro):
    data = json.loads((pro / "coverage-reference.json").read_text(encoding="utf-8"))
    digest = sha256((pro / "confirm24.py").read_bytes()).hexdigest()
    if digest != data["script_sha256"]:
        raise ValueError("Confirmatory script differs from the archived reference")
    rows = data["rows"]
    keys = {(p, m) for p in ("H0", "Om", "joint") for m in (0.682689492137, 0.95)}
    if len(rows) != len(keys) or {(r["parameter"], r["nominal"]) for r in rows} != keys:
        raise ValueError("Missing or duplicated coverage result")
    if data["N"] != 2000 or data["passed"] is not True:
        raise ValueError("Unexpected coverage run")
    for row in rows:
        fraction = row["count"] / data["N"]
        if not (row["passed"] is True and 0 <= row["negative_count"] < row["count"]
                and 0 <= row["lower"] <= fraction <= row["upper"] <= 1):
            raise ValueError(f"Inconsistent coverage entry: {row}")
    joint = next(r for r in rows if r["parameter"] == "joint" and r["nominal"] == 0.95)
    if (joint["count"], joint["negative_count"]) != (1899, 1063):
        raise ValueError("Review the reported joint coverage and negative control")


if __name__ == "__main__":
    total = check_links(ROOT, GUIDES)
    check_reference(ROOT / "pro")
    print(f"{total} internal links across {len(GUIDES)} documents and coverage metadata verified.")
