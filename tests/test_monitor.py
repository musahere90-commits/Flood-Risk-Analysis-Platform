"""Synthetic software fixtures only. No provider registration, network or real state."""
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from gis import monitoring as m
from gis.api import monitor as api
from gis.api.schemas import Problem

NOW=datetime(2025,5,1,12,tzinfo=timezone.utc)


def fixture():
    row=dict(id="synthetic1",dataset="synthetic",sensor="test",provider="test",reference="test",
             resolution="point",variable="level",license="test",units="m",quality="VERIFIED",
             sha256="0"*64,crs="EPSG:4326",value=2,time=NOW.isoformat(),acquired=NOW.isoformat())
    future=(NOW+timedelta(hours=2)).isoformat()
    f=dict(row,id="synthetic2",initialized=row["time"],issued=row["time"],expires=future,
           time=future,horizon_hours=2,inputs=[row["id"]],validated=True,version="test",
           model="test",validation="test",uncertainty="test")
    return dict(schema="floodscope.monitor.v1",boundary="test",reviewed=True,scope="swat",
                classification="PROVIDER_EVIDENCE",observations=[row],forecasts=[f])


@pytest.mark.parametrize("bad",[dict(validated=False),dict(horizon_hours=1),dict(inputs=[]),
                               dict(units="feet"),dict(inputs=["other"]),dict(value=float("nan"))])
def test_forecast_gates(bad):
    doc=fixture()
    doc["forecasts"][0].update(bad)
    with pytest.raises(ValueError):
        m.feed(doc,"test",NOW)


def test_observation_identity():
    doc=fixture()
    with pytest.raises(ValueError):
        m.feed(doc,"wrong",NOW)
    doc["observations"]*=2
    with pytest.raises(ValueError):
        m.feed(doc,"test",NOW)


def test_rain_gap():
    first=dict(fixture()["observations"][0],variable="rain_day",units="mm/day")
    later=dict(first,time=(NOW+timedelta(days=2)).isoformat(),id="other")
    assert m.series([first,later])[0]["accumulation_mm"] is None
    assert m.series([first])[0]["accumulation_mm"]==2


def test_lifecycle():
    obs,fc=m.feed(fixture(),"test",NOW)
    assert fc[0]["status"]=="CURRENT_ISSUE"
    cfg=m.config(dict(notifications=True,rules=[dict(variable="level",sensor="test",forecast=x,
        threshold=2,hours=3,basis="illustrative",severity="REVIEW") for x in (True,False)]))
    state=dict(alerts=[],notifications=[])
    for _ in range(2):
        m.update(state,dict(quality=dict(inputs=[]),observations=obs,forecasts=fc),cfg,NOW)
    assert len(state["alerts"])==len(state["notifications"])==2
    a=next(row for row in state["alerts"] if row["category"]=="OBSERVATION")
    b=next(row for row in state["alerts"] if row["category"]=="FORECAST")
    m.transition(a,"acknowledge",NOW)
    m.transition(a,"resolve",NOW)
    with pytest.raises(ValueError):
        m.transition(a,"resolve",NOW)
    m.update(state,None,None,NOW+timedelta(hours=2))
    assert (a["status"],b["status"])==("RESOLVED","EXPIRED")


def test_probe(monkeypatch):
    assert api.probe(False)["status"]=="DISABLED"
    def fail():
        raise api.requests.Timeout("private")
    monkeypatch.setattr(api.requests,"Session",fail)
    assert "private" not in str(api.probe(True))
    assert api.probe(True)["status"]=="CONNECTION_FAILED"


def test_schedule_and_ledger(tmp_path):
    assert not m.config({})["interval_minutes"]
    with pytest.raises(ValueError):
        m.config(dict(interval_minutes=1))
    manager=SimpleNamespace(submit=Mock())
    api.scheduled(manager)
    assert manager.submit.call_args.args[0]["trigger"]=="schedule"
    api.ledger(tmp_path,lambda s:s["checks"].append("test"))
    path=tmp_path/"data/processed/monitor/state.json"
    path.write_bytes(path.read_bytes().replace(b"test",b"edit"))
    with pytest.raises(Problem):
        api.ledger(tmp_path)


def test_assistant():
    data=dict(insights=[dict(id="rain",sources=["test"],text="test")])
    assert api.respond(data,"rain?","")["sources"]==["test"]
    assert api.respond(data,"more","rain")["sources"]==["test"]
    assert "No live" in api.respond(data,"today?","rain")["text"]


def test_assistant_topic_boundaries():
    data = dict(insights=[dict(id=k, text=k, sources=["fixture"]) for k in ("rain", "quality")],
                quality={"missing": ["DEM"]}, alerts=[], forecasts=[],
                impact={"active_model": None}, hydrology={"observations": []})
    assert api.respond(data, "Terrain available?", "")["topic"] == "quality"
    assert api.respond(data, "Training results?", "")["topic"] == "model"
    assert api.respond(data, "Rainfall?", "")["topic"] == "rain"
    assert api.respond(data, "Drainage?", "")["topic"] == ""
    for question in ("Currently raining?", "real-time rainfall?", "real time rainfall?"):
        assert "No live" in api.respond(data, question, "rain")["text"]
    for question, context in [("", ""), ("x"*301, ""), ("rain", "invalid")]:
        with pytest.raises(Problem):
            api.respond(data, question, context)
