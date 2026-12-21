"""Report-level observations. No spatial inference or imputation."""
import re
from pathlib import Path

import numpy as np
import pandas as pd


def district_names(reference: Path) -> set[str]:
    rows = re.findall(r"^\| ([A-Z ]+) \| \d+ \|", reference.read_text(encoding="utf8"), re.M)
    if len(set(rows)) != 35:
        raise ValueError("review PBS roster format")
    return set(rows)


def review(frame: pd.DataFrame, names: set[str]) -> tuple[pd.DataFrame, dict]:
    """Keep source precision and report suspect row indices before any export."""
    out = frame.copy()
    required = ["record_id", "source", "source_url", "district", "description", "event_date"]
    for col in required + ["published", "longitude", "latitude", "affected"]:
        out[col] = out[col].astype("string").str.strip().replace("", pd.NA)
    issues = {"missing": out[required].isna().any(axis=1),
              "duplicate": out.record_id.duplicated(False) | out.duplicated(
                  ["source_url", "event_date", "district", "description"], keep=False),
              "district": ~out.district.str.upper().isin(names),
              "url": ~out.source_url.str.startswith("https://", na=False)}
    dates = out.event_date
    year = dates.str.fullmatch(r"\d{4}", na=False)
    def invalid(s):
        return s.notna() & (~s.str.fullmatch(r"\d{4}-\d{2}-\d{2}", na=False)
                            | pd.to_datetime(s, format="%Y-%m-%d", errors="coerce").isna())
    issues["date"] = (invalid(dates) & ~year) | invalid(out.published)
    today = pd.Timestamp.now("UTC").date().isoformat()
    issues["chronology"] = ((dates > today) | (out.published > today)
                             | (out.published < dates) | (dates < "1800")).fillna(False)
    out["precision"] = np.where(year, "year", "day")
    out.loc[dates.isna(), "precision"] = pd.NA
    issues["coordinate_pair"] = out.latitude.isna() ^ out.longitude.isna()
    for col, low, high in [("longitude", -180, 180), ("latitude", -90, 90),
                           ("affected", 0, 2**63 - 1)]:
        v = pd.to_numeric(out[col], errors="coerce")
        bad = ~v.between(low, high).fillna(False)
        if col == "affected":
            bad |= v.mod(1).ne(0)
        issues[col] = out[col].notna() & bad
    return out, {k: out.index[v].tolist() for k, v in issues.items()}
