"""Private stages, immutable named runs and checksum-based output verification."""
import json
import os
import re
from datetime import datetime, timezone

from ..acquire import digest


def now():
    return datetime.now(timezone.utc).isoformat()


def encode(value):
    return json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+"\n"


def paths(project,job):
    if (not re.fullmatch("[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}",job)
            or re.fullmatch("CON|AUX|PRN|NUL|COM[0-9]|LPT[0-9]",job,re.I)):
        raise ValueError("use a simple new job identifier")
    roots = [project/"data/processed/analysis"/job,project/"reports/analysis"/job]
    for p in roots:
        if p.resolve()!=project.resolve()/p.relative_to(project) or p.is_symlink():
            raise ValueError("unsafe analysis destination")
    return roots


def checks(folder):
    result = {}
    for p in sorted(folder.rglob("*")):
        if p.is_symlink() or not p.resolve().is_relative_to(folder.resolve()):
            raise ValueError("linked output")
        if p.is_file():
            if not p.stat().st_size:
                raise ValueError("empty output")
            result[p.relative_to(folder).as_posix()] = digest(p)
    return result


def render(report):
    ctx = report["context"]
    a = ctx["aoi"]
    lines = [f"# Analysis {ctx['job']}", "", f"**{report['status']}** | {ctx['classification']}",
             "", f"{a['name']} ({a['key']}) | reference {a['year']} | provisional {a['provisional']}",
             f"Source CRS {ctx['source_crs']} | local metric CRS {ctx['target_crs']}",
             "", f"Started {ctx['started']} | finished {report['ended']}",
             "", "## Processing stages", "", "| Stage | Status | Detail |","|---|---|---|"]
    for name,stage in sorted(report["stages"].items()):
        detail = "; ".join(stage["warnings"]+stage["errors"]) or "See statistics below"
        lines.append(f"| {name} | {stage['status']} | {detail} |")
    if "source_job" in ctx:
        lines.extend(["", "## Susceptibility evidence", "",
                      f"Phase 2.4 job {ctx['source_job']} / assessment month {ctx['parameters']['month']}",
                      f"Source report SHA-256 {ctx['source_report_sha256']}",
                      "Index and ordinal classes are provisional screening outputs only.",
                      "", "### Output digests", ""])
        lines.extend(f"- {name} / {sha}" for name,sha in report["artifacts"].items())
        if not report["artifacts"]:
            lines.append("No susceptibility rasters were published.")
    lines.extend(["","## Inputs",""])
    for r in ctx["inputs"]:
        lines.append(f"- {r['dataset_id']} / {r['path']} / {r['state']} / {r['sha256'] or 'no digest'}")
    for name,stage in sorted(report["stages"].items()):
        if stage["statistics"]:
            lines.extend(["",f"## {name.title()}","","~~~json",encode(stage["statistics"]).strip(),"~~~"])
    lines.extend(["","## Coverage and missing data","","~~~json",encode(ctx.get("coverage",{})).strip(),"~~~"])
    lines.extend(["","## Parameters and evidence","","~~~json",encode(ctx["parameters"]).strip(),"~~~",
                  "",f"Private output root {ctx['outputs']}. File hashes are recorded in report.json.",
                  "",*report["limitations"]])
    return "\n".join(lines)+"\n"


def normalized(report):
    """Compare analytical content independently of run identity, file encoding and wall time."""
    snapshot = json.loads(encode(report))
    for key in ("ended","processing_seconds","artifacts"):
        snapshot.pop(key,None)
    for key in ("started","job","outputs"):
        snapshot["context"].pop(key,None)
    for stage in snapshot["stages"].values():
        for key in ("started","ended","duration_seconds"):
            stage.pop(key,None)
    return snapshot


def publish(project,report,staging):
    products, reports = paths(project,report["context"]["job"])
    if any(os.path.lexists(p) for p in (products,reports)):
        raise FileExistsError("job already exists, use a new --job")
    report["artifacts"] = checks(staging)
    doc = encode(report)
    md = render(report)
    products.parent.mkdir(parents=True,exist_ok=True)
    reports.parent.mkdir(parents=True,exist_ok=True)
    # Reserve both destinations exclusively. A completion marker is installed last.
    products.mkdir()
    reports.mkdir()
    for rel in report["artifacts"]:
        dest = products/rel
        dest.parent.mkdir(exist_ok=True,parents=True)
        os.link(staging/rel,dest)
    for name,content in (("report.md",md),("report.json",doc)):
        temp = staging/name
        temp.write_text(content,encoding="utf8",newline="\n")
        os.link(temp,reports/name)
    marker_path = staging/"checksums.sha256"
    with marker_path.open("x",encoding="ascii") as marker:
        for name in ("report.json","report.md"):
            marker.write(f"{digest(reports/name)}  {name}\n")
    os.link(marker_path,reports/"checksums.sha256")


def verify(project,job):
    products,reports = paths(project,job)
    for name in ("report.json","report.md","checksums.sha256"):
        p = reports/name
        if not p.is_file() or p.is_symlink():
            raise ValueError("unpublished or unsafe job")
    lines = (reports/"checksums.sha256").read_text().splitlines()
    if lines != [f"{digest(reports/n)}  {n}" for n in ("report.json","report.md")]:
        raise ValueError("report digest mismatch")
    report = json.loads((reports/"report.json").read_text(encoding="utf8"))
    if (report["context"]["job"] != job or not products.is_dir() or checks(products)!=report["artifacts"]
            or (reports/"report.md").read_text(encoding="utf8")!=render(report)):
        raise ValueError("report or output integrity failure")
    return report
