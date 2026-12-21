"""Bounded A4 research briefs with standard PDF fonts and WinAnsi text."""
import textwrap


def literal(value):
    return str(value).encode("cp1252", "replace").replace(b"\\", b"\\\\").replace(
        b"(", b"\\(").replace(b")", b"\\)").replace(b"\r", b" ").replace(b"\n", b" ")


def brief(doc, digest):
    lines = []

    def add(value, heading=False):
        for part in textwrap.wrap(str(value), 66 if heading else 85):
            lines.append((part, heading))

    add(doc["generated"]+"    |    "+doc["id"])
    add(doc["scope"])
    add("Period: "+(" to ".join(doc["period"]) if doc["period"] else "All records"))
    add("Executive summary", True)
    evidence = doc["evidence"]
    add(f'{len(doc["rows"])} rows. '+str(evidence.get("status") or evidence.get("risk")
        or evidence.get("rainfall", {}).get("status") or "Descriptive inventory"))
    add(doc["limitations"])
    add("Method and provenance", True)
    add(dict(rainfall="Unweighted native cell centres in mm/month. Missing months excluded.",
             spatial="Footprint and valid sample fractions by area. Native centres, no interpolation.",
             history="Reviewed citations by district. Preserve overlapping reports.",
             workflow="Recorded job states. Check published job reports separately.",
             readiness="Inventory checks and scientific blockers by source.",
             quality="Receipt and dataset checks by source.",
             monitoring="Historical and reviewed snapshots only. No live feed.",
             forecast="External forecast records with issue times. No local forecasting.",
             alert_history="Research review flags only. No public warnings.",
             geographic="Swat support and inventory gaps. No impact estimates.",
             hydrology="Reviewed measurement records only. No live sensors.",
             research="Findings from native rainfall sampling and historical evidence.").get(doc["category"],"ML research. Metrics use spatial partitions. See JSON for settings and lineage."))
    if doc["category"].startswith("ml_"):
        for key in ("dataset","model","target","period","definitions","validation","model_sha256"):
            add(f"{key}: {evidence.get(key)}")
        for k,v in evidence.get("metrics",{}).items():
            if not isinstance(v,list):
                add(f"{k}: {v}")
    add("JSON SHA-256: "+digest)
    if evidence.get("sha256"):
        add("Source SHA-256: "+evidence["sha256"])
    for item in evidence.get("inputs", []):
        add(f'{item["dataset_id"]}  {item.get("sha256") or "Checksum unavailable"}')
    for i, row in enumerate(doc["rows"], 1):
        add(f"Result {i}", True)
        for key, value in row.items():
            add(f'{key}: {value if value is not None else "Unavailable"}')
    if len(lines)>4400:
        raise ValueError("brief too long")

    objects = [b"<< /Type /Catalog /Pages 2 0 R >>", b"",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Courier /Encoding /WinAnsiEncoding >>",
               b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"]
    kids = []
    for page, start in enumerate(range(0, len(lines), 44), 1):
        index = len(objects)+1
        kids.append(f"{index} 0 R")
        stream = bytearray(b"0.05 0.17 0.25 rg 0 758 595 84 re f\n")

        def write(y, value, font="F1 9", color="0.09 0.18 0.24"):
            stream.extend(f"BT {color} rg /{font} Tf 50 {y} Td (".encode()+
                          literal(value)+b") Tj ET\n")

        write(789, "FloodScope   /   "+doc["category"].title(), "F2 21", "1 1 1")
        for j, (line, title) in enumerate(lines[start:start+44]):
            write(728-j*15, line, "F2 10" if title else "F1 9")
        write(36, f"RESEARCH   /   {doc['schema']}                                   PAGE {page}")
        objects.extend([f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] /Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {index+1} 0 R >>".encode(),
                        f"<< /Length {len(stream)} >>\nstream\n".encode()+stream+b"endstream"])
    objects[1] = f"<< /Type /Pages /Count {len(kids)} /Kids [{' '.join(kids)}] >>".encode()
    output = bytearray(b"%PDF-1.4\n")
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(len(output))
        output.extend(f"{i} 0 obj\n".encode()+obj+b"\nendobj\n")
    xref = len(output)
    output.extend(f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode())
    for offset in offsets:
        output.extend(f"{offset:010} 00000 n \n".encode())
    output.extend(f"trailer\n<< /Root 1 0 R /Size {len(objects)+1} >>\nstartxref\n{xref}\n%%EOF\n".encode())
    return bytes(output)
