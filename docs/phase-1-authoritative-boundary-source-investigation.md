# Phase 1 | Authoritative district boundary sources for Khyber Pakhtunkhwa

Research date: 18 December 2026. Target: the district geography used in Pakistan's 2023 census.

**Decision: request the census geometry from PBS before selecting a layer.** PBS documents digital district boundaries and identifies all six areas separately in its tables. No reviewed source established a publicly downloadable district polygon release with a documented link to the 2023 census geography. Restricted or unpublished layers may exist.

## What would establish a match?

A custodian should identify the product, geographic level, effective date and census crosswalk. A usable release needs polygon data, district identifiers, CRS and terms covering analysis and intended publication. A dated table, a PDF map, a government-hosted viewer or 35 names alone cannot establish those facts. The [existing comparison](phase-1-pbs-2023-district-reference.md) is a name audit only.

## Source register

Links point to original institutional sources. Counts refer to administrative records unless explicitly identified as feature counts. Unknown means the reviewed material did not establish the field. No candidate had a verified polygon feature count or CRS.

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

## Recommended next step

1. Through the [PBS data request form](https://www.pbs.gov.pk/data-request/), request only the KP district polygons used for Census 2023 Table 1. Ask for the freeze date, district codes, six named records, CRS, format, source agency, edition history and treatment of South Waziristan. Request a metadata sheet or feature inventory first if geometry is restricted.
2. Ask PBS to confirm fees, MOU, attribution, local storage, derivative analysis, public map display and redistribution of downloadable geometry separately. If unavailable, seek notification schedules from the Board and a dated edition from KP GIS or SoP. Require a documented census crosswalk before acceptance.
3. Keep geometry selection open. Confirm discrepancies with custodians rather than enforcing a feature count. A later approved inspection should verify identifiers, effective dates and the actual six geometries.

**Scope and access limits.** Some official materials were accessible only through indexed text, including the KP GIS program description, selected PBS report pages and SoP materials. The SoP and NSDI homepages did not open directly. This is a public-source review, not proof that a restricted dataset does not exist. No application was filed, no polygon data was acquired or changed, and no spatial assignment was made.
