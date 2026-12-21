# Publication scope

| Class | Git decision |
|---|---|
| A Python, browser, tests and workflow source | Include reviewed text |
| B Guides, architecture and screenshots | Include documentation after attribution and privacy review |
| C Synthetic monthly CSV | Include as example only |
| D Boundary, rainfall, terrain, rivers | Keep originals and receipts local under data/raw |
| E Derived products | Keep data/interim, data/processed and models local. Review compact reports and images separately before public distribution |
| F Synthetic tests | Include generators and small fixtures without provider records |
| G Credentials, private notes and restricted inputs | Exclude |
| H Caches, logs and temporary builds | Exclude |

The earlier local raw tree contained 24,680,507 bytes. The supplied project ZIP lacked the historical CHIRPS original. No new large-file storage is required. Preserve the existing tracked blueprint, which is a historical planning document and not a description of all implemented components. The owner authorized publication of the project-owned blueprint and existing history; see the [release verification](FLOWSCOPE_GITHUB_FINAL_REPORT.md).

Follow [manual acquisition](manual-data-acquisition.md) and [registration](../data/README.md). Obtain the pinned geoBoundaries snapshot for the AOI and UCSB CHC CHIRPS v3 for rainfall. Obtain NASA SRTM for terrain and HydroRIVERS for drainage only under applicable provider terms. Retain provider, edition, source link, citation, retrieval date, checksum and required notices. See [provider terms and dependencies](data-source-register.md). Keep PDMA and NDMA publications with their original attribution. A source URL does not establish redistribution permission.

No project license was found. The owner can consider permissive MIT or Apache-2.0 terms or a reciprocal GPL license after checking ownership and compatibility. No grant is assumed here. GDAL, Python packages in requirements.txt and browser dependencies retain their own licenses. Review installed distribution notices before bundling binaries. Software licensing cannot grant provider rights.
