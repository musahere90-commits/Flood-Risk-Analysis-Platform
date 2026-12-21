# Local installation and verification

Run commands from the repository root. Windows PowerShell examples and a POSIX shell alternative are provided. This project has no frontend build step. Use a recent browser, a GIS Python environment, and Node 20 or later for JavaScript tests.

## Existing GIS workstation

~~~powershell
# Run from the repository root (.) with your GIS Python environment active.
python -c "import sys, tornado, geopandas, numpy, pyproj, shapely; print(sys.executable, sys.version)"
gdalinfo --version
python -m gis data status
python -m gis.api.app --host 127.0.0.1 --port 8000
~~~

Open [FloodScope](http://127.0.0.1:8000/). The verified development interpreter was Python 3.10.21 with GDAL 3.11.4 utilities. Rasterio was absent. The installed GDAL tools support the existing fallback. For terrain and previews also check gdal_translate, gdalbuildvrt and gdalwarp on PATH.

## New environment

These commands are for a new checkout only. Use a Python version with compatible wheels, such as Python 3.11. Install the GDAL command-line tools separately through a compatible GIS distribution if needed.

~~~powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip check
python -c "import geopandas, pyproj, shapely, gis.api.app"
python -m gis.api.app --host 127.0.0.1 --port 8000
~~~

On Linux or macOS use:

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m pip check
python -c "import geopandas, pyproj, shapely, gis.api.app"
python -m gis.api.app --host 127.0.0.1 --port 8000
~~~

Ubuntu users can install the GDAL command-line tools with `sudo apt-get install gdal-bin`. On macOS, install GDAL using a compatible GIS package manager. Match the version of Python and dependencies to their available wheels.

No PostgreSQL initialization is needed. Provider originals and local processing outputs are excluded from Git. A clean checkout can show unavailable views until you supply the [pinned boundary and originals](DATA_SOURCES.md). Historical citation access also depends on local evidence files.

## Supply the public AOI before tests

Review [provider attribution](DATA_SOURCES.md). From the repository root on a new checkout, use PowerShell to fetch only the pinned 2019 development boundary. The command refuses to replace a file and fails closed on a different digest.

~~~powershell
$entry = (Get-Content data/datasets.json -Raw | ConvertFrom-Json).geo2019
$dest = Join-Path 'data/raw' $entry.path
if (!(Test-Path -LiteralPath $dest)) {
    $tmp = New-TemporaryFile
    Invoke-WebRequest -UseBasicParsing -Uri $entry.url -OutFile $tmp.FullName -TimeoutSec 60
    if ((Get-FileHash $tmp.FullName).Hash -ne $entry.sha256) { throw 'Boundary mismatch' }
    [IO.File]::Copy($tmp.FullName, (Join-Path $PWD $dest), $false)
}
if ((Get-FileHash $dest).Hash -ne $entry.sha256) { throw 'Check existing boundary' }
python -m pip check
python -m gis data status
~~~

Platform-neutral equivalent (run from the repository root with the Python environment active). The digest and source are taken from the tracked dataset register, and an existing file is never overwritten.

~~~python
import hashlib, json, pathlib, urllib.request
entry = json.loads(pathlib.Path("data/datasets.json").read_text())["geo2019"]
dest = pathlib.Path("data/raw") / entry["path"]
if not dest.exists():
    with urllib.request.urlopen(entry["url"], timeout=60) as response:
        body = response.read(entry["limit"] + 1)
    if len(body) > entry["limit"] or hashlib.sha256(body).hexdigest() != entry["sha256"]:
        raise ValueError("Boundary size or digest mismatch")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("xb") as out:
        out.write(body)
if hashlib.sha256(dest.read_bytes()).hexdigest() != entry["sha256"]:
    raise ValueError("Check existing boundary")
~~~

Public snapshot availability is external. If the endpoint is unavailable, obtain the exact archived release manually and check its digest. Missing environmental sources are expected in a fresh checkout.

## Verification in a second terminal

~~~powershell
python -m pytest -q -rs
node --test tests/setup.test.cjs tests/frontend.test.mjs
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
Invoke-RestMethod http://127.0.0.1:8000/api/v1/environment/layers
~~~

Use the same interpreter in each terminal. If pytest is missing, follow the new environment instructions above to install the project requirements. Leave database variables unset for offline testing. Optional tests report unmet requirements.

## Troubleshooting

- If the port is occupied, inspect the running instance first. For an isolated local check use --port 8012 and browse http://127.0.0.1:8012/. Keep the default same-origin API setting.
- If the live inventory disagrees with the CLI after a Python code change, let active jobs finish, stop the old server in its terminal with Ctrl+C, start the current code, then reload the browser. A browser refresh alone cannot update Python code.
- If the catalog is empty, inspect Dataset Center, source receipts and Reports Center. Check linked integrity before rerunning anything. Never recreate a missing receipt by hand.
- On an offline connection use the manual provider workflow. No map tiles or third-party scripts are required.
- For screenshots, open Overview and Map after verification finishes. Check the source attribution, date, provisional boundary and legend. Keep credentials and private paths out of published images.
