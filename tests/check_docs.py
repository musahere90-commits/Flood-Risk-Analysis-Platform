"""Check local links from the release entry points without network access."""
import re
from pathlib import Path

root = Path(__file__).resolve().parents[1]
files = set(root.glob("*.md"))
for folder in ("docs", ".github", "reports"):
    files.update((root / folder).rglob("*.md"))
for required in ("README.md", "CONTRIBUTING.md", "RELEASE_NOTES.md", "SECURITY.md",
                 "data/README.md", "docs/README.md", "docs/INSTALLATION.md",
                 "docs/API.md", "docs/ARCHITECTURE.md", "docs/SECURITY.md",
                 "docs/TESTING.md", "docs/CI_CD.md", "docs/EXPORT_FORMATS.md",
                 "docs/FLOODSCOPE_V1_FINAL_REPORT.md"):
    files.add(root / required)
for path in sorted(files):
    body = path.read_text(encoding="utf-8")
    if not body.strip():
        raise SystemExit(f"empty {path.name}")
    for link in re.findall(r"\]\(([^)]+)\)",body):
        target = link.split("#",1)[0]
        if target and "://" not in target and not (path.parent/target).is_file():
            raise SystemExit(f"broken link in {path.name}: {target}")
print(f"Checked {len(files)} release documents")
