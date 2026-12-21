"""Fixed, local child entry point. JSON only, no dynamic imports from requests."""
import json
import os
import subprocess
import sys
from pathlib import Path

from .registry import LIMIT, encode


def isolated_fit(data,family,parameters):
    payload=encode(dict(data={k:data[k] for k in ("rows","features")},family=family,config=parameters))
    if len(payload)>LIMIT:
        raise ValueError("training payload too large")
    env={k:v for k,v in os.environ.items() if k.upper() in
         {"SYSTEMROOT","PATH","TEMP","TMP","WINDIR","HOME","USERPROFILE","LANG","GDAL_DATA","PROJ_DATA","PROJ_LIB"}}
    env.update(OMP_NUM_THREADS="1",MKL_NUM_THREADS="1",OPENBLAS_NUM_THREADS="1",PYTHONDONTWRITEBYTECODE="1")
    result=subprocess.run([sys.executable,"-m","ml.worker"],cwd=Path(__file__).resolve().parents[1],
                          input=payload,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,env=env,timeout=240)
    if result.returncode==2:
        raise ValueError("invalid partitions")
    if result.returncode or len(result.stdout)>LIMIT:
        raise RuntimeError("training worker failed")
    return json.loads(result.stdout)


if __name__=="__main__":
    from .learning import fit
    try:
        sys.stdout.buffer.write(encode(fit(**json.loads(sys.stdin.buffer.read(LIMIT+1)))))
    except ValueError:
        sys.exit(2)
