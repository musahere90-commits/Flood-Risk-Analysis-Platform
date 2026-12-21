# Phase 1 | Authoritative district boundary sources for Khyber Pakhtunkhwa

Research date: 18 December 2026. Target: the district geography used in Pakistan's 2023 census.

**Decision: request the census geometry from PBS before selecting a layer.** PBS documents digital district boundaries and identifies all six areas separately in its tables. No reviewed source established a publicly downloadable district polygon release with a documented link to the 2023 census geography. Restricted or unpublished layers may exist.

## What would establish a match?

A custodian should identify the product, geographic level, effective date and census crosswalk. A usable release needs polygon data, district identifiers, CRS and terms covering analysis and intended publication. A dated table, a PDF map, a government-hosted viewer or 35 names alone cannot establish those facts. The [existing comparison](phase-1-pbs-2023-district-reference.md) is a name audit only.

## Source register

Links point to original institutional sources. Counts refer to administrative records unless explicitly identified as feature counts. Unknown means the reviewed material did not establish the field. No official census layer in this register had a verified polygon count or CRS.

| Official custodian and resource | Administrative date, coverage and count | Format and CRS | Download and access evidence |
|---|---|---|---|
| Pakistan Bureau of Statistics (PBS), [GIS administrative and census boundary layers](https://www.pbs.gov.pk/gis/) | Pakistan, Census 2023 context. District layers documented. Individual release date and KP feature count unknown. | ArcGIS preparation workflow. Delivery format and CRS unknown. | No public district vector link or documented feature export verified. Seek approval through PBS headquarters. Release and reuse terms unknown. |
| PBS, [Administrative Units](https://www.pbs.gov.pk/wp-content/uploads/2020/07/Administrative-Units-2023.pdf), [district list](https://www.pbs.gov.pk/wp-content/uploads/2020/07/List-of-Administrative-Districts-2023.pdf) and [KP Table 1](https://www.pbs.gov.pk/wp-content/uploads/census_tables/tables/table_1_kp_districts.pdf) | National registers dated 1 March 2023, provincial census table. KP has 35 districts in 7 divisions. | PDF tables. CRS inapplicable. | Public PDF links. PBS describes attribution for open aggregate tables. No geometry or vector rights conveyed. |
| PBS, [KP Provincial Census Report, Annexure D](https://www.pbs.gov.pk/wp-content/uploads/2020/07/Provincial-Census-Report-2023-KPK.pdf#page=172) | KP, Census 2023. Table 2.2 reports 35 districts. No polygon count. | District and subdivision maps in PDF. Underlying CRS unknown. | Published report link. Indexed map pages verified, direct retrieval unreliable. No separately licensed vector export established. |
| KP Planning and Development Department, [central GIS Hub](https://pndkp.gov.pk/gis-hub/) | Province-wide departmental GIS initiative including merged areas. Reference year and count unknown. | Program description in HTML. Layer format and CRS unknown. | Describes government data sharing. No public census layer, release license or export verified. Ask for a dated catalog entry and source custodian. |
| KP Revenue and Estate Department, [Board of Revenue](https://revenue.kp.gov.pk/board-of-revenue/) and [merged districts settlement project](https://revenue.kp.gov.pk/settlement-and-land-record-7-districts/) | Province-wide demarcation responsibilities. Project covers selected merged areas. No dated province-wide district count established for a layer. | HTML project and mandate pages. District file format and CRS unknown. | No verified public district polygon release or license. Seek gazette notifications, effective dates and approved district limits via the [department](https://revenue.kp.gov.pk/contact/). Revenue estates are a different unit. |
| KP Local Government Department, [city and tehsil directory](https://lgkp.gov.pk/page/city-tehsil-local-governments) and KP Code, [Local Government Act, Twelfth Schedule, p. 77](https://kpcode.kp.gov.pk/uploads/THE_KHYBER_PAKHTUNKHWA_LOCAL_GOVERNMENT_ACT_2013.pdf#page=77) | KP. Directory date unknown. Statutory zones concern finance commission representation. Neither establishes the census freeze or a polygon count. | HTML and statutory PDF. CRS inapplicable. | Public references only. No district vector or geometry license identified. |
| Survey of Pakistan (SoP), [District Maps product family, Ministry of Defence Year Book 2022–23, section 4.3](https://www.mod.gov.pk/SiteImage/Downloads/Year%20Book%202022-2023%20Final%20dated%2022-3-2024.pdf#page=94) | National map program. Year book period does not date individual editions. KP coverage and count unknown. | District maps listed. Digital polygon format and CRS unknown. | No matching vector order code, open license or download verified. Ask [SoP](https://www.sop.gov.pk/) for the edition index, lineage, supply terms and publication requirements. |
| Ministry of Defence, [National Spatial Data Infrastructure](https://www.nsdi.gov.pk/) | Pakistan. No verified KP release year or count. | Portal and data search entry. Layer format and CRS unknown. | Indexed navigation available. Live catalog access could not be verified. No matching product ID, service URL or license established. |

### Access and publication

[PBS dissemination policy](https://www.pbs.gov.pk/data-dissemination/) distinguishes open statistical products from controlled materials. Its restriction on block-level assets does not settle district-level eligibility. The map schedule describes paper sizes and JPG/PDF products. Charges for these products do not establish a vector price. PBS directs map distribution through Islamabad headquarters with approval and an MOU where required.

[SoP's posted amendments, pp. 2–5](https://www.sop.gov.pk/SiteImage/Misc/files/Surveying%20and%20mapping%20Rules%20Amendment%202023%20printed%20and%20published.pdf#page=2) discuss the official base map for thematic maps, licensing for general-purpose maps and atlases, and an application and fee schedule that includes website maps. The posted text has incomplete notification details. Verify the operative gazette, current fees and applicability to interactive thematic maps with SoP before publication. Permission to obtain data and permission to publish a web map are separate questions. No license, fee or exemption is assumed for this project.

## Six district checks

Page numbers below refer to [PBS Table 1](https://www.pbs.gov.pk/wp-content/uploads/census_tables/tables/table_1_kp_districts.pdf). Serial numbers refer to the KP column of the [1 March register](https://www.pbs.gov.pk/wp-content/uploads/2020/07/List-of-Administrative-Districts-2023.pdf#page=1), not GIS identifiers. **Distinct census rows verified for all six. Separate polygon records remain unverified for every row.**

| PBS district | Table page / register serial | Additional evidence and unresolved boundary question |
|---|---|---|
| TORGHAR | 9 / 14 | KP directory lists Torghar in Hazara. No corresponding local label. Obtain the dated perimeter and neighboring district limits. |
| LOWER CHITRAL | 4 / 2 | PBS operational list distinguishes Chitral subdivision. Local file and KP directory use Chitral. Confirm the census division line with Upper Chitral. |
| UPPER CHITRAL | 9 / 1 | PBS operational list distinguishes Mastuj subdivision. Register marks district created after Census 2017. Request a separate polygon identifier. |
| LOWER KOHISTAN | 5 / 11 | Named separately in KP directory and marked post-2017 in PBS list. Confirm limits relative to Kolai Palas and Upper Kohistan. |
| UPPER KOHISTAN | 9 / 10 | Named separately in KP directory. The unqualified local Kohistan label cannot establish which territory it covers. |
| KOLAI PALAS KOHISTAN | 4 / 12 | Register uses KOLAI PALLAS KOHISTAN and marks it post-2017. KP directory shortens this to Kolai Palas. Request a code crosswalk and effective boundary notification. |

The [PBS field operations list, p. 196](https://www.pbs.gov.pk/wp-content/uploads/2020/07/FOP-final-26-2-23-1.pdf#page=196) distinguishes the two Chitral districts. Operational census codes should not be used as polygon IDs without a crosswalk. KP's finance schedule mentions Chitral Lower and Chitral Upper while the directory groups Chitral. These products serve different purposes. None proves the footprint of the local Chitral or Kohistan feature.

## Follow-up evidence and decision (18 December 2026)

**Keep geometry selection open.** The preferred source is the original PBS district layer used for KP Table 1, with its dated district code list. No reviewed vector release qualifies for adoption or public display. Public availability of the PBS layer remains unresolved.

Access date for the records below and the five agency checks is 18 December 2026. Links in the source register above identify the agency pages. Publication dates are unknown unless specified. Administrative reference dates, notification dates, software edits and catalog builds are recorded separately. The review covered public pages, indexed government documents and service metadata. No features were requested or downloaded.

### Agency checks and access

- **PBS GIS — partially verified.** The GIS page explicitly includes district boundaries in its ArcGIS workflow. The [Census Project Management Unit report, PDF p. 68](https://www.pbs.gov.pk/wp-content/uploads/2020/07/CPMU-report-final-16-02-24.pdf#page=68) lists 1 April to 31 August 2022 for boundary freezing in the project schedule. This schedule alone cannot date the final district edition used for Census 2023. No layer identifier, district code table tied to that edition, CRS or public vector export was established. The dissemination page confirms the headquarters approval route. District vector eligibility for individual academic users remains unknown.
- **KP Planning and Development GIS Hub — unverified.** The indexed program page describes departmental data sharing. Direct access to the Hub failed. The department's separate WASHNet map opened and identifies an older source below.
- **KP Board of Revenue — unverified.** The Board confirms demarcation responsibilities. A [Revenue and Estate Department meeting record dated 19 November 2025](https://revenue.kp.gov.pk/general-news/progress-review-meetingbor/) mentions a district complex for South Waziristan Lower at Wana. This is evidence of later administrative usage only. No operative boundary schedule or province-wide 2023 vector edition was established.
- **Survey of Pakistan District Maps — unverified.** The indexed Ministry year book, p. 94, confirms a product family for the 2022–23 reporting period. Edition, KP inventory, digital supply and applicable academic or web publication terms remain unresolved. The SoP homepage did not open directly.
- **Pakistan NSDI — unverified.** The indexed [NSDI homepage](https://nsdi.gov.pk/) lists a data search engine. Direct access to the www portal failed. No accessible catalog record linked a district service to the census. Across the five agencies, searches for downloadable files, ArcGIS REST layers and WFS services did not establish a qualifying endpoint. Access failures leave catalog coverage unknown.

### Vector candidates and comparators

| Product and evidence | Administrative and release dates | Access, spatial evidence and classification |
|---|---|---|
| [KP WASHNet Map, OCHA COD-AB boundaries](https://washnet.pndkp.gov.pk/gis-map-new/) | Map credits 2022 boundaries. Census 2023 supplies population denominators. Publication date unknown. | **Incompatible as a documented 2023 edition.** The map's download control does not establish vector export. Indexed page text reported HTTP 404 for the [referenced asset](https://washnet.pndkp.gov.pk/wp-content/themes/themeWASHNet/GIS/kp_districts.geojson?v=1796896451). Asset availability was not tested independently. Codes, CRS, completeness and reuse rights unknown. |
| [pak_admbnda_adm2_wfp_20220909, FeatureServer layer 0](https://services.arcgis.com/Sf0q24s0oDKgX14j/ArcGIS/rest/services/pak_admbnda_adm2_wfp_20220909/FeatureServer/0) | Name contains 20220909. Last edit shown as 3/6/2023. Administrative year and publication date unconfirmed. | **Partially verified** for technical metadata only. Polygon service, spatial reference 4326, GeoJSON query support, nullable ADM2_EN and ADM2_PCODE fields and validity dates. No values inspected. No confirmed PBS lineage, code equivalence, complete KP coverage or reuse grant. Identity with the WASHNet file is unknown. |
| [geoBoundaries gbOpen PAK-ADM2-23200576](https://www.geoboundaries.org/api/current/gbOpen/PAK/ADM2/) | Represents 2019. Catalog source update 28 October 2024, build 6 November 2026. Original publication date unknown. | **Incompatible as a 2023 reference.** Catalog reports Public Domain and provides download links. Existing local validation records CRS84 and 126 national features without a province field. Neither technical validity nor the license label establishes the census footprint. |

No candidate meets the **verified** threshold. No reviewed district vector was conclusively shown to be **restricted** either. An empty copyright field, a public query endpoint or a map viewer supplies no affirmative reuse terms. Obtain written terms for academic processing, derived results, static maps, public web display, tiles and redistribution separately before recommending publication.

### District reconciliation

The [PBS National Census Report 2023, Figure 3.3, PDF p. 130](https://www.pbs.gov.pk/wp-content/uploads/2020/07/National-Census-Report-2023-1.pdf#page=130) provides a second 35-entry KP comparison. The [PBS release announcement](https://www.pbs.gov.pk/release-of-national-and-provincial-census-reports-of-population-and-housing-census-2023-2/) is dated 21 October 2025. The indexed figure and 1 March register supplement the earlier Table 1 audit. Direct retrieval of Table 1 failed during this follow-up. The figure uses Malakand Protected Area where Table 1 uses Malakand. Confirm the scope by code.

| Census reporting units | Evidence and unresolved spatial test |
|---|---|
| Batagram | Figure 3.3 also uses Batagram. Local row 113 uses Battagram. Require a dated code match before accepting the spelling variant. |
| Lower Chitral and Upper Chitral | Both appear separately in the figure. Local row 102 supplies one Chitral label. Request both IDs and the shared boundary. |
| Lower Kohistan, Upper Kohistan and Kolai Palas Kohistan | Figure 3.3 distinguishes all three and uses Palas. The register uses Pallas. Local row 107 cannot allocate territory among the three. Require separate IDs, limits and spelling correspondence. |
| Torghar | Both the figure and register identify Torghar. No local name match establishes its perimeter. Coverage may be present under another label or absent. |
| South Waziristan | Figure 3.3 and register entry 35 each show one unit. The [Election Commission notification of 30 November 2023, NA-42, p. 12](https://ecp.gov.pk/storage/files/2/Delimitation%202023/Form-7%20National%20Assembly%20-%20Dated%2031-11-2023.pdf#page=12) names Upper and Lower districts separately. [Voter statistics as of 13 December 2023, rows 66–67](https://ecp.gov.pk/storage/files/3/District%20Wise%20Voters%20Statistics%20as%20on%2013%20December%202023.pdf#page=2) corroborate the distinction. Neither establishes the legal split date or whether the two footprints together reproduce the census unit. Request the notification and PBS crosswalk before combining or assigning features. |

For a future authorized inspection, reconcile every Table 1 unit to dated identifiers, including multipart records. Check missing or duplicated codes, null or invalid polygons, gaps, overlaps and the combined extent against an independent province perimeter of the same date. The current review establishes no candidate's geographic completeness.

## Recommended next step

1. Through the [PBS data request form](https://www.pbs.gov.pk/data-request/), request only the KP district polygons used for Census 2023 Table 1. Ask for the freeze date, district codes, six named records, CRS, format, source agency, edition history and treatment of South Waziristan. Request a metadata sheet or feature inventory first if geometry is restricted.
2. Ask PBS to confirm fees, MOU, attribution, local storage, derivative analysis, public map display and redistribution of downloadable geometry separately. If unavailable, seek notification schedules from the Board and a dated edition from KP GIS or SoP. Require a documented census crosswalk before acceptance.
3. Keep geometry selection open. Confirm discrepancies with custodians rather than enforcing a feature count. A later approved inspection should verify identifiers, effective dates and the actual six geometries.

**Scope and access limits.** Some official materials were accessible only through indexed text, including the KP GIS program description, selected PBS report pages and SoP materials. The SoP and NSDI homepages did not open directly. This is a public-source review, not proof that a restricted dataset does not exist. No application was filed, no polygon data was acquired or changed, and no spatial assignment was made.
