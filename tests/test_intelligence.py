"""Read-only genuine comparisons plus isolated in-memory policy tests."""
import numpy as np
import pytest

from gis.analysis import intelligence as I, pipeline
from gis.api import analytics, service
from gis.api.schemas import Problem
from gis.intake import months


def rows(end="2022-12"):
    return [dict(month=m,status="COMPLETE",mean=1,missing=0) for m in months("2022-01",end)]


def test_complete_periods_and_no_baseline():
    result = I.rainfall(rows(), "2022-01", "2022-12", pipeline.DEFAULTS)
    assert result["annual"][0]["total_mm"] == 12
    assert result["seasonal"][0]["total_mm"] == 4
    assert result["anomaly"] == "NO_CONFIGURED_BASELINE"


def test_missing_month_and_incomplete_spatial_support():
    data = rows("2022-11")
    data[7].update(status="PARTIAL",missing=1)
    result = I.rainfall(data,"2022-01","2022-12",pipeline.DEFAULTS)
    assert result["missing_or_partial"] == ["2022-08","2022-12"]
    assert result["fully_sampled"] == 10
    for group in ("annual","seasonal"):
        assert result[group][0]["total_mm"] is None
        assert "partial_mm" not in result[group][0]


def test_empty_time_range_evidence():
    result = I.rainfall([],"2022-08","2022-08",pipeline.DEFAULTS)
    assert result["status"] == "DATA_UNAVAILABLE"
    assert result["annual"][0]["status"] == "INELIGIBLE"
    assert result["seasonal"][0]["total_mm"] is None


def test_duplicate_month():
    with pytest.raises(ValueError):
        I.rainfall(rows()*2,"2022-01","2022-12",pipeline.DEFAULTS)


def test_classes_have_inclusive_lower_bounds():
    assert I.distribution(np.array([0,49.9,50,100,150,200,250,300])).tolist()==[2,1,1,1,1,1,1]


@pytest.mark.parametrize("invalid",[-1,10001,np.nan,np.inf])
def test_invalid_values(invalid):
    with pytest.raises(ValueError):
        I.distribution(np.array([invalid]))


def test_review_retains_all_ids_and_distinguishes_zero():
    item = dict(district="Test",event_date="2000-01-01",reference="test",location="Test",
                description="Note",confidence="moderate",affected=0)
    data = [dict(item,record_id="a"), dict(item,record_id="b",description=" NOTE "),
            dict(item,record_id="c",reference="other",affected=None)]
    h = I.historical(dict(records=data,sha256="fixture"))
    assert h["observations"]==3 and h["publications"]==2
    assert h["overlaps"][0]["record_ids"]==["a","b","c"]
    assert h["potential_duplicates"]==[["a","b"]]
    assert h["missing"]["coordinates"]==["a","b","c"]
    assert h["missing"]["affected"]==["c"]
    assert h["by_month"]["2000-01"]==h["districts"]["Test"]
    assert h["confidence"]["moderate"]==["a","b","c"]
    assert len(data)==3
    with pytest.raises(ValueError):
        I.historical(dict(records=data*2,sha256="fixture"))


def test_unknowns_are_not_matches():
    h = I.historical(dict(records=[{"record_id":"a"},{"record_id":"b"}],sha256="fixture"))
    assert h["overlaps"]==h["potential_duplicates"]==[]
    assert h["publications"]==0
    assert h["by_month"]=={"Unknown":["a","b"]}
    assert I.historical(dict(records=[],sha256=None))["completeness_pct"]["affected"] is None


def test_missing_input_insights():
    findings = I.insights({"monthly":[], "fully_sampled":0},{},{"missing":["srtm/example"]})
    assert any("Terrain unavailable" in i["text"] for i in findings)
    assert all(i["sources"] for i in findings)
    assert not any(" mm " in i["text"] for i in findings)


def test_no_unbounded_requests():
    with pytest.raises(Problem) as err:
        analytics.dispatch("summary",dict(start="2020-01",end="2022-01"))
    assert err.value.code=="INVALID_INTERVAL"


def test_real_product_if_available():
    root = service.inventory.ROOT
    job = "swat-rain-202208-p210"
    raw = root/"data/raw/rainfall/chirps/v3/chirps-v3.0.2022.08.tif"
    if not raw.exists() or not (root/"reports/analysis"/job/"checksums.sha256").exists():
        pytest.skip("registered CHIRPS and published Swat job required")
    report = service.report(job,True)
    data = analytics.dispatch("summary",{})
    month = data["rainfall"]["monthly"][0]
    expected = report["stages"]["rainfall"]["statistics"]["monthly"][0]
    for k in ("mean","median","minimum","maximum","stddev","valid","missing","nodata_percent"):
        assert month[k]==pytest.approx(expected[k])
    assert sum(month["counts"])==month["valid"]
    assert month["source"]["sha256"]==I.digest(raw)
    assert data["quality"]["inputs"][0]["checks"]["integrity"]=="PASS"
    c = data["comparisons"]["monthly"][0]
    assert c["crs_compatible"] and c["swat"]["footprint"]["percent"]==pytest.approx(100)
    assert c["difference_mm"]==pytest.approx(month["mean"]-c["development_window"]["mean"])
    assert data["insights"][0]["sources"]==[month["source"]["dataset_id"]]
    assert data["rainfall"]["annual"][0]["total_mm"] is None
