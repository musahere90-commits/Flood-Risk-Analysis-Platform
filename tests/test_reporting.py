"""Report consistency, input failures and preservation. No network or database."""
import json

import pytest

from gis import reporting as report
from gis.acquire import digest, manifest
from gis.alignment import CONFIG, load_aoi_config

RAW = CONFIG.parent / "raw"
SOURCE = RAW / manifest()["geo2019"]["path"]


def test_published_pair_agrees():
    data = json.loads((report.ROOT / report.EVIDENCE).read_text(encoding="utf8"))
    md = (report.ROOT / report.MARKDOWN).read_text(encoding="utf8")
    assert report.render_markdown(data) == md
    assert data["boundary_source"]["sha256"] == manifest()["geo2019"]["sha256"]
    assert data["nominal_grid"]["tile_ids"] == load_aoi_config()["candidate_tiles"]["srtm"]
    assert data["areas"]["swat"]["provisional"] is True
    for value in data["raster_evidence"].values():
        assert value is None or value == "UNVERIFIED"
    for area in data["areas"].values():
        assert area["geometry"]["valid"] and not area["geometry"]["empty"]
        assert area["crs"]["coordinate_order"] == ["longitude", "latitude"]
        assert list(area["tiles"]) == data["nominal_grid"]["tile_ids"]
        assert f"{area['area_km2']:,.6f}" in md
        for row in [*area["tiles"].values(), area["combined"]]:
            if row["classification"] == "COMPLETE":
                assert row["uncovered_geometry_empty"] and row["uncovered_km2"] == 0
                assert row["intersection_km2"] == area["area_km2"]
            assert f"{row['intersection_km2']:,.6f} | {row['coverage_percent']:,.6f} | {row['classification']}" in md


def test_regenerate_from_pinned_input(tmp_path, monkeypatch):
    if not SOURCE.is_file():
        pytest.skip("pinned boundary unavailable")
    monkeypatch.setenv("FLOOD_RAW", str(RAW))
    before = digest(SOURCE)
    report.generate(tmp_path)
    paths = [tmp_path / report.EVIDENCE, tmp_path / report.MARKDOWN]
    first = [file.read_bytes() for file in paths]
    report.generate(tmp_path)
    assert first == [file.read_bytes() for file in paths]
    regenerated = json.loads(first[0])
    published = json.loads((report.ROOT / report.EVIDENCE).read_bytes())
    for key in ("swat", "development-window"):
        actual = regenerated["areas"][key]
        expected = published["areas"][key]
        assert actual["bounds"] == expected["bounds"]
        assert actual["area_km2"] == pytest.approx(expected["area_km2"], rel=1e-10)
        for tile, result in actual["tiles"].items():
            assert result["classification"] == expected["tiles"][tile]["classification"]
            assert result["intersection_km2"] == pytest.approx(
                expected["tiles"][tile]["intersection_km2"], rel=1e-10)
    assert before == digest(SOURCE) == regenerated["boundary_source"]["sha256"]


def test_missing_boundary_writes_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("FLOOD_RAW", str(tmp_path))
    with pytest.raises(FileNotFoundError, match="missing AOI source"):
        report.generate(tmp_path)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("tiles", [[], ["N34E072", "N34E072"], ["invalid"]])
def test_invalid_candidates(tmp_path, tiles):
    config = load_aoi_config()
    config["candidate_tiles"]["srtm"] = tiles
    path = tmp_path / "bad.json"
    path.write_text(json.dumps(config), encoding="utf8")
    with pytest.raises(ValueError, match="candidate|distinct|SRTM"):
        report.build_evidence(config_path=path, raw_root=tmp_path)


def test_preserve_unrelated_outputs(tmp_path):
    md = tmp_path / report.MARKDOWN
    js = tmp_path / report.EVIDENCE
    md.parent.mkdir(parents=True)
    md.write_text("Personal notes", encoding="utf8")
    with pytest.raises(FileExistsError):
        report.generate(tmp_path)
    assert not js.exists()
    js.parent.mkdir(parents=True)
    js.write_text("{}", encoding="utf8")
    with pytest.raises(FileExistsError):
        report.generate(tmp_path)
    assert md.read_text() == "Personal notes" and js.read_text() == "{}"


@pytest.mark.parametrize("args, expected", [(["--help"], 0), (["--unknown"], 2)])
def test_report_cli_rejects_writes(monkeypatch, args, expected):
    monkeypatch.setattr(report, "generate", lambda: pytest.fail("unexpected report write"))
    with pytest.raises(SystemExit) as exit_info:
        report.main(args)
    assert exit_info.value.code == expected


def test_report_cli_default(monkeypatch):
    calls = []
    monkeypatch.setattr(report, "generate", lambda: calls.append("generated"))
    report.main([])
    assert calls == ["generated"]
