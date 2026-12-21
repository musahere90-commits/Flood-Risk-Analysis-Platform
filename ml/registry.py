"""Offline review pins and immutable, content-addressed local research records."""
import json
import os
import re
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from gis.alignment import _unique
from gis.analysis.jobs import now
from gis.acquire import digest

LIMIT = 8_000_000
KINDS = ("datasets","models","maps","events")
KEY = r"ml-[0-9a-f]{32}"


def encode(value):
    return json.dumps(value,sort_keys=True,allow_nan=False,separators=(",",":")).encode()


def checked(root, path):
    if path.resolve()!=root.resolve()/path.relative_to(root) or path.is_symlink():
        raise ValueError("linked path")
    return path


def reviewed(root, name, pin):
    file=checked(root,root/"data/interim"/(name+".json"))
    expected=os.getenv(pin)
    if not expected:
        return None
    if not re.fullmatch("[a-f0-9]{64}",expected) or file.stat().st_size>1_000_000:
        raise ValueError("review digest")
    data=file.read_bytes()
    if sha256(data).hexdigest()!=expected:
        raise ValueError("review mismatch")
    return dict(json.loads(data,object_pairs_hook=_unique),review_sha256=expected)


class Registry:
    def __init__(self, root):
        self.root=Path(root).resolve()
        self.base=checked(self.root,self.root/"data/processed/ml")

    def folder(self,kind,key):
        if kind not in KINDS or not re.fullmatch(KEY,key):
            raise ValueError("invalid artifact")
        return checked(self.root,self.base/kind/key)

    def publish(self,kind,key,body,writer=None):
        folder=self.folder(kind,key)
        folder.parent.mkdir(parents=True,exist_ok=True)
        if os.path.lexists(folder):
            raise FileExistsError(key)
        with TemporaryDirectory(dir=folder.parent) as tmp:
            stage=Path(tmp)/"record"
            stage.mkdir()
            if writer:
                writer(stage)
            assets={p.name:digest(p) for p in stage.iterdir()}
            record=dict(body,id=key,kind=kind,created=now(),version=1,assets=assets)
            raw=encode(record)
            if len(raw)>LIMIT:
                raise ValueError("oversized artifact")
            (stage/"record.json").write_bytes(raw)
            (stage/"sha256").write_text(sha256(raw).hexdigest(),encoding="ascii")
            stage.rename(folder)

    def get(self,kind,key):
        folder=self.folder(kind,key)
        path=checked(self.root,folder/"record.json")
        pin=checked(self.root,folder/"sha256")
        if not folder.is_dir():
            raise FileNotFoundError(key)
        if not path.is_file() or not pin.is_file() or path.stat().st_size>LIMIT or pin.stat().st_size!=64:
            raise ValueError("invalid artifact")
        raw=path.read_bytes()
        checksum=sha256(raw).hexdigest()
        if checksum!=pin.read_text(encoding="ascii"):
            raise ValueError("checksum")
        row=json.loads(raw,object_pairs_hook=_unique)
        if (row["version"]!=1 or row["kind"]!=kind or row["id"]!=key
                or set(row["assets"])!=({"score.tif","class.tif"} if kind=="maps" else set())):
            raise ValueError("record identity")
        for name,expected in row["assets"].items():
            file=checked(self.root,folder/name)
            if file.stat().st_size>LIMIT or digest(file)!=expected:
                raise ValueError("asset mismatch")
        return dict(row,sha256=checksum)

    def records(self,kind,select=lambda row: row):
        folder=checked(self.root,self.base/kind)
        if not folder.exists():
            return []
        keys=[]
        for f in folder.iterdir():
            if re.fullmatch(KEY,f.name):
                keys.append(f.name)
            if len(keys)>100:
                raise ValueError("archive older runs")
        return sorted((select(self.get(kind,k)) for k in keys),key=lambda r:r["created"],reverse=True)

    def approval(self,model):
        review=reviewed(self.root,"ml-review","FLOOD_ML_REVIEW_SHA256")
        if not review or review.get("model")!=model["id"]:
            return None
        cuts=review["thresholds"]
        if not isinstance(cuts,list) or any(type(v) not in (int,float) for v in cuts):
            raise ValueError("invalid cuts")
        if (model["parameters"]["split"]!="holdout" or review["model_sha256"]!=model["sha256"]
                or not review["reviewer"] or not review["rationale"] or not review["independent_evidence"]
                or review["decision"]!="APPROVED" or review["dataset_sha256"]!=model["dataset_sha256"]
                or not 0<review["minimum_balanced_accuracy"]<=model["metrics"]["balanced_accuracy"]
                or not 0<review["minimum_recall"]<=model["metrics"]["recall"]
                or len(cuts)!=4 or not 0<cuts[0]<cuts[1]<cuts[2]<cuts[3]<1):
            raise ValueError("approval failed")
        return review

    def active(self):
        events=self.records("events")
        if not events or not events[0]["activate"]:
            return None
        model=self.get("models",events[0]["model"])
        review=self.approval(model)
        if review and review["review_sha256"]==events[0]["review_sha256"]:
            return model["id"]
        return None
