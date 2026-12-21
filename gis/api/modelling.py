"""ML jobs share the GIS queue, verified products and session report service."""
from importlib.metadata import version, PackageNotFoundError
from uuid import uuid4
import json
import re

from ml.worker import isolated_fit
from ml import learning, mapping, samples
from ml.registry import Registry, reviewed, checked, KEY, KINDS
from . import service, products, analytics
from .schemas import Problem, public
from ..analysis import jobs
from ..acquire import digest
from ..alignment import _unique

LABEL_PIN="FLOOD_ML_LABELS_SHA256"
OPERATIONS={"build":"datasets","train":"models","predict":"maps","activate":"events","deactivate":"events"}
REPORTS=("ml_dataset","ml_experiment","ml_evaluation","ml_explanation","ml_comparison","ml_map")


def engine():
    try:
        return version("scikit-learn")
    except PackageNotFoundError:
        return None


def labels(root):
    survey=reviewed(root,"ml-labels",LABEL_PIN)
    if survey and (survey.get("classification")!="OBSERVED" or
                   re.search(r"(?i)synthetic|fixture",json.dumps(survey))):
        raise Problem(409,"NON_OBSERVATIONAL_LABELS")
    return survey


def supplement(root,key):
    if key not in samples.EXTRA:
        raise ValueError("unknown predictor")
    doc=reviewed(root,"ml-"+key,"FLOOD_ML_"+key.upper()+"_SHA256")
    if doc is not None and doc["variable"]!=key:
        raise ValueError("wrong derivative")
    return doc


def matrix(root, ids, survey):
    items=[]
    extra=[key[6:] for key in ids if key.startswith("extra-") and key[6:] in samples.EXTRA]
    for key in ids:
        if key.startswith("extra-") and key[6:] in samples.EXTRA:
            continue
        preview=products.catalog(None,"products/"+key+"/preview")
        m=preview["metadata"]
        if m["id"]!=key or m["layer"] not in (*samples.FEATURES,"aspect") or m["validation"]!="VERIFIED":
            raise Problem(409,"INVALID_PREDICTOR")
        items.append((m,preview["preview"]))
    meta,base=items[0]
    if meta["layer"]!="rainfall":
        raise Problem(422,"RAINFALL_SUPPORT_REQUIRED")
    cells=base["cells"]
    columns={"rainfall":[c[2] for c in cells]}
    aoi=service.pipeline.resolve_aoi("swat",raw_root=root/"data/raw")
    for m,_ in items[1:]:
        key=m["layer"]
        if key in columns or m["aoi"]["sha256"]!=meta["aoi"]["sha256"]:
            raise Problem(422,"INCOMPATIBLE_PREDICTORS")
        file=jobs.paths(root,m["job"])[0]/products.LAYERS[key][1]
        if key=="aspect":
            for variable in ("northness","eastness"):
                if variable in columns:
                    raise ValueError("duplicate aspect")
                columns[variable]=samples.aggregate(file,variable,m,aoi,cells)
        else:
            columns[key]=samples.aggregate(file,key,m,aoi,cells)
        if digest(file)!=m["sha256"]:
            raise Problem(409,"INTEGRITY_FAILURE")
    sources=[m for m,_ in items]
    for key in extra:
        doc=supplement(root,key)
        if not doc:
            raise Problem(409,"PREDICTOR_UNAVAILABLE")
        columns[key]=samples.supplemental(doc,meta,cells)
        sources.append(dict(id="extra-"+key,sha256=doc["review_sha256"],validation="VERIFIED",
                            inputs=[dict({k:v for k,v in doc.items() if k!="values"},sha256=doc["source_sha256"])]))
    return samples.matrix(meta,cells,columns,sources,survey)


def require_current(reg,data):
    survey=labels(reg.root)
    if not survey or not data["labels"] or survey["review_sha256"]!=data["labels"]["review_sha256"]:
        raise Problem(409,"VERIFIED_LABELS_REQUIRED")
    fresh=matrix(reg.root,[m["id"] for m in data["sources"]],survey)
    if any(data[k]!=json.loads(json.dumps(v)) for k,v in fresh.items()):
        raise Problem(409,"STALE_DATASET")


def run(root,req):
    reg=Registry(root)
    action=req["operation"]
    kind=OPERATIONS[action]
    key=req["job"]
    writer=None
    if action=="build":
        doc=matrix(root,req["products"],labels(root))
        doc["status"]="LABELS_REQUIRED" if not doc["labels"] else "REVIEW_SAMPLE_SUPPORT"
    elif action=="train":
        data=reg.get("datasets",req["dataset"])
        require_current(reg,data)
        try:
            doc=isolated_fit(data,req["family"],req["parameters"])
        except ValueError as exc:
            raise Problem(409,"INSUFFICIENT_OR_INVALID_PARTITIONS") from exc
        if doc["features"]!=data["features"] or doc["family"]!=req["family"]:
            raise Problem(409,"INVALID_MODEL")
        doc.update(dataset=data["id"],dataset_sha256=data["sha256"],target=data["target"],
                   status="EXPERIMENTAL",limitations="Spatial diagnostics only. No operational probability.")
    elif action=="deactivate":
        doc=dict(activate=False,status="INACTIVE")
    else:
        model=reg.get("models",req["model"])
        review=reg.approval(model)
        if not review:
            raise Problem(409,"INDEPENDENT_REVIEW_REQUIRED")
        data=reg.get("datasets",model["dataset"])
        require_current(reg,data)
        if data["sha256"]!=model["dataset_sha256"]:
            raise Problem(409,"STALE_DATASET")
        if action=="activate":
            doc=dict(activate=True,model=model["id"],review_sha256=review["review_sha256"],status="ACTIVE")
        else:
            if reg.active()!=model["id"]:
                raise Problem(409,"MODEL_INACTIVE")
            doc=mapping.predict(data,model,review)
            doc.update(dataset=data["id"],model=model["id"],review=review,status="RESEARCH_ONLY")
            writer=lambda folder:mapping.rasters(doc,folder)
    if len(reg.records(kind,compact))>=100:
        raise Problem(409,"ARCHIVE_REQUIRED")
    reg.publish(kind,key,doc,writer)
    reg.get(kind,key)
    return doc["status"]


def request(manager,op,body):
    if op not in OPERATIONS:
        raise Problem(404,"UNKNOWN_ENDPOINT")
    try:
        params=json.loads(body,object_pairs_hook=_unique)
        fields={"build":{"products"},"train":{"dataset","family","parameters"},
                "activate":{"model"},"deactivate":set(),"predict":{"model"}}[op]
        if not isinstance(params,dict) or params.keys()!=fields:
            raise ValueError
        if op=="build":
            ids=params["products"]
            if not isinstance(ids,list) or not 1<=len(ids)<=6+len(samples.EXTRA) or len(set(ids))!=len(ids):
                raise ValueError
            for i,item in enumerate(ids):
                if not isinstance(item,str):
                    raise ValueError
                if i and item.startswith("extra-") and item[6:] in samples.EXTRA:
                    continue
                suffix=r"rainfall\.[0-9]{4}-[0-9]{2}" if i==0 else "(elevation|slope|aspect|proximity|rivers)"
                if not re.fullmatch(r"[a-zA-Z0-9_-]{1,64}\."+suffix,item):
                    raise ValueError
        for k in ("model","dataset"):
            if k in params and not re.fullmatch(KEY,params[k]):
                raise ValueError
        if op=="train":
            if params["family"] not in learning.FAMILIES:
                raise ValueError
            params["parameters"]=learning.parameters(params["parameters"])
            if not engine():
                raise Problem(503,"ML_DEPENDENCY_REQUIRED")
            if not labels(manager.root):
                raise Problem(409,"VERIFIED_LABELS_REQUIRED")
    except (TypeError,ValueError,RecursionError):
        raise Problem(422,"INVALID_ML_REQUEST")
    return manager.submit(dict(kind="ml",operation=op,job="ml-"+uuid4().hex,aoi="swat",**params))


def compact(row):
    return {k:v for k,v in row.items() if k not in
            {"rows","cells","folds","state","sources","explanation","labels","review"}}


def compare(reg,key):
    ref=reg.get("models",key)
    return [dict(model=m["id"],family=m["family"],**{k:v for k,v in m["metrics"].items()
                 if isinstance(v,(float,int))}) for m in reg.records("models",compact)
            if (m["partition"],m["dataset_sha256"])==(ref["partition"],ref["dataset_sha256"])]


def overview(manager,reg):
    available=products.catalog(manager,"products")["products"]
    sources=[item for item in available if item["layer"] in (*samples.FEATURES,"aspect")]
    for key in samples.EXTRA:
        doc=supplement(reg.root,key)
        if doc:
            sources.append(dict(id="extra-"+key,layer=key,month=doc["month"],status="REVIEW_PIN_PRESENT"))
    history=analytics.dispatch("history",{})["summary"]
    survey=labels(reg.root)
    datasets=reg.records("datasets",lambda d:dict(compact(d),current_labels=bool(
        survey and d["labels"] and d["labels"]["review_sha256"]==survey["review_sha256"])))
    models=reg.records("models",compact)
    return dict(engine=engine(),families=learning.FAMILIES,defaults=learning.DEFAULTS,
        predictors={k:v for k,v in samples.FEATURES.items() if k not in ("northness","eastness")} |
                   {"aspect":("unitless","SRTMGL1 v003","mean northness and eastness")},
        future={k:v for k,v in samples.FUTURE.items() if not any(p["layer"]==k for p in sources)},products=sources,
        labels="REVIEW_PIN_PRESENT" if survey else "VERIFIED_LABELS_REQUIRED",
        target=samples.TARGET,observations=history["observations"],
        missing_coordinates=len(history["missing"]["coordinates"]),
        datasets=datasets,
        models=[dict(id=m["id"],family=m["family"],created=m["created"],dataset=m["dataset"],
                 approved=bool(reg.approval(m)),status=m["status"]) for m in models],
        active=reg.active(),maps=reg.records("maps",compact),
        jobs=[manager.status(j) for j in manager.names() if re.fullmatch(KEY,j)][:100])


def dispatch(manager,method,route,body):
    reg=Registry(manager.root)
    try:
        if method=="POST":
            if re.fullmatch("jobs/"+KEY+"/cancel",route):
                if json.loads(body)!={}:
                    raise Problem(422,"INVALID_ML_REQUEST")
                return manager.cancel_ml(route.split("/")[1])
            return request(manager,route,body)
        if route=="health":
            return dict(engine=engine(),label_pin=bool(labels(reg.root)),active=reg.active())
        if route in ("overview","predictors"):
            info=overview(manager,reg)
            return products.bounded(info if route=="overview" else
                                    {k:info[k] for k in ("products","predictors","future")})
        if route in KINDS:
            return products.bounded(dict(records=reg.records(route,compact)))
        match=re.fullmatch(r"(datasets|models|maps|jobs)/("+KEY+r")(?:/(evaluation|explanation|compare|verify|artifact|score|class))?",route)
        if not match:
            raise Problem(404,"UNKNOWN_ENDPOINT")
        kind,key,action=match.groups()
        if kind=="jobs" and not action:
            return manager.status(key)
        if kind not in KINDS:
            raise Problem(404,"UNKNOWN_ENDPOINT")
        row=reg.get(kind,key)
        if action=="verify":
            return dict(id=key,sha256=row["sha256"],integrity="VERIFIED")
        if kind=="maps":
            model=reg.get("models",row["model"])
            if reg.active()!=model["id"] or reg.approval(model)!=row["review"]:
                raise Problem(409,"MODEL_INACTIVE")
            source=reg.get("datasets",model["dataset"])
            if source["sha256"]!=model["dataset_sha256"]:
                raise Problem(409,"STALE_DATASET")
            require_current(reg,source)
            if action in ("score","class"):
                name=action+".tif"
                path=checked(reg.root,reg.folder(kind,key)/name)
                content=path.read_bytes()
                from hashlib import sha256
                if sha256(content).hexdigest()!=row["assets"][name]:
                    raise Problem(409,"INTEGRITY_FAILURE")
                return ("tif",key+"-"+action,content)
        if kind=="models":
            if action=="compare":
                return dict(records=compare(reg,key))
            if action in ("evaluation","explanation"):
                return row["metrics" if action=="evaluation" else action]
            if action=="artifact":
                from ml.registry import encode
                row.pop("sha256")
                return ("json",key,encode(row))
        if action:
            raise Problem(404,"UNKNOWN_ENDPOINT")
        return {k:v for k,v in row.items() if k!="state"}
    except FileNotFoundError:
        raise Problem(404,"ML_RECORD_UNAVAILABLE")
    except (KeyError,ValueError,OSError,TypeError,RecursionError):
        raise Problem(409,"ML_INTEGRITY_FAILURE")


def report(manager,kind,key):
    reg=Registry(manager.root)
    resource="datasets" if kind=="ml_dataset" else "maps" if kind=="ml_map" else "models"
    row=dispatch(manager,"GET",resource+"/"+key,b"")
    model=(None if resource=="datasets" else row if resource=="models"
           else reg.get("models",row["model"]))
    data=row if not model else reg.get("datasets",model["dataset"])
    if (not data["sources"] or any(m.get("validation")!="VERIFIED" for m in data["sources"])
            or (data["labels"] and (data["labels"].get("classification")!="OBSERVED"
            or re.search(r"(?i)synthetic|fixture",json.dumps(data["labels"]))))):
        raise Problem(409,"UNVERIFIED_REPORT_SOURCE")
    if model and data["sha256"]!=model["dataset_sha256"]:
        raise Problem(409,"STALE_DATASET")
    evidence=dict(dataset=data["id"],dataset_sha256=data["sha256"],period=data["period"],
                  target=data["target"],definitions=data["definitions"],aoi=data["aoi"],
                  inputs=[dict(dataset_id=s["id"],sha256=s["sha256"],inputs=s["inputs"]) for s in data["sources"]],
                  labels=data["labels"],model=model["id"] if model else None,status=row["status"])
    if model:
        evidence.update(model_sha256=model["sha256"],validation=model["parameters"],
                        partition=model["partition"],metrics=model["metrics"],versions=model["versions"])
    if kind=="ml_map":
        evidence["review"]=row["review"]
    if kind=="ml_comparison":
        rows=compare(reg,key)
    elif kind=="ml_explanation":
        rows=[dict(feature=k,importance=v) for k,v in row["explanation"]["permutation"].items()]
        evidence["explanation"]=row["explanation"]
    else:
        rows=[compact(row)]
    return rows,public(evidence)
