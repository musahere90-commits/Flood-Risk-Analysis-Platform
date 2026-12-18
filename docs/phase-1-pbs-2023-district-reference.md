# Phase 1 | Khyber Pakhtunkhwa district names, Census 2023

**Decision: hold geometry selection.** The 35 census rows are a dated reference. They do not establish a target feature count for the national file.

## Evidence and method

- [PBS provincial census report, section 2.17, Table 2.2, printed p. 50 (PDF p. 72)](https://www.pbs.gov.pk/wp-content/uploads/2020/07/Provincial-Census-Report-2023-KPK.pdf#page=72) records 7 divisions and 35 districts and describes the 2018 merger of former FATA areas. [Administrative Units 2023, p. 1](https://www.pbs.gov.pk/wp-content/uploads/2020/07/Administrative-Units-2023.pdf) confirms the count as of 1 March 2023.
- [PBS Khyber Pakhtunkhwa Table 1, PDF pp. 1?9](https://www.pbs.gov.pk/wp-content/uploads/census_tables/tables/table_1_kp_districts.pdf) provides the primary names below. Only DISTRICT rows were selected. Wrapped labels were joined, excluding the generic DISTRICT suffix from the name. No tehsils, subdivisions or rural/urban totals were added.
- [PBS district list, p. 1, KP entries 1?35](https://www.pbs.gov.pk/wp-content/uploads/2020/07/List-of-Administrative-Districts-2023.pdf) supplies a second spelling check and post-2017 annotations. The provincial report and district list were checked via indexed PBS excerpts when direct PDF access failed.
- [geoBoundaries catalog](https://www.geoboundaries.org/api/current/gbOpen/PAK/ADM2/) identifies PAK-ADM2-23200576 as representing 2019. The local file has no province field. Only shapeName was compared, without spatial selection. See the [original feature IDs and envelopes](phase-1-pak-adm2-gis-validation.md).

Input: `data/raw/boundaries/geoBoundaries-PAK-ADM2.geojson`  
SHA-256: `FB910D85DAF6EEF60CC67FB32A1A568174067DCF6CC5654629C8A06B7328BBB0`

## District reference and comparison

Literal case-sensitive matches: 0. PBS uses capitals. Comparing names in uppercase only gives 28 exact spelling matches. Seven PBS names lack exact matches: one spelling candidate, five with broader label candidates, and one without a clear candidate. Candidate labels are review notes only. They do not establish geographic correspondence or containment.

| PBS Table 1 name | PDF page | Original shapeName or candidate | Finding |
|---|---:|---|---|
| ABBOTTABAD | 1 | Abbottabad | Exact spelling |
| BAJAUR | 1 | Bajaur | Exact spelling |
| BANNU | 1 | Bannu | Exact spelling |
| BATAGRAM | 2 | Battagram | Possible spelling variant |
| BUNER | 2 | Buner | Exact spelling |
| CHARSADDA | 2 | Charsadda | Exact spelling |
| DERA ISMAIL KHAN | 2 | Dera Ismail Khan | Exact spelling |
| HANGU | 3 | Hangu | Exact spelling |
| HARIPUR | 3 | Haripur | Exact spelling |
| KARAK | 3 | Karak | Exact spelling |
| KHYBER | 3 | Khyber | Exact spelling |
| KOHAT | 3 | Kohat | Exact spelling |
| KOLAI PALAS KOHISTAN | 4 | Kohistan | Broader label only |
| KURRAM | 4 | Kurram | Exact spelling |
| LAKKI MARWAT | 4 | Lakki Marwat | Exact spelling |
| LOWER CHITRAL | 4 | Chitral | Broader label only |
| LOWER DIR | 4 | Lower Dir | Exact spelling |
| LOWER KOHISTAN | 5 | Kohistan | Broader label only |
| MALAKAND | 5 | Malakand | Exact spelling |
| MANSEHRA | 5 | Mansehra | Exact spelling |
| MARDAN | 5 | Mardan | Exact spelling |
| MOHMAND | 5 | Mohmand | Exact spelling |
| NORTH WAZIRISTAN | 6 | North Waziristan | Exact spelling |
| NOWSHERA | 6 | Nowshera | Exact spelling |
| ORAKZAI | 6 | Orakzai | Exact spelling |
| PESHAWAR | 7 | Peshawar | Exact spelling |
| SHANGLA | 7 | Shangla | Exact spelling |
| SOUTH WAZIRISTAN | 7 | South Waziristan | Exact spelling |
| SWABI | 8 | Swabi | Exact spelling |
| SWAT | 8 | Swat | Exact spelling |
| TANK | 8 | Tank | Exact spelling |
| TORGHAR | 9 | None | No clear name candidate |
| UPPER CHITRAL | 9 | Chitral | Broader label only |
| UPPER DIR | 9 | Upper Dir | Exact spelling |
| UPPER KOHISTAN | 9 | Kohistan | Broader label only |

## Administrative questions

- BATAGRAM is also the spelling in the PBS district list. Confirm Battagram by code or dated documentation before linking.
- The list marks UPPER CHITRAL, LOWER KOHISTAN and KOLAI PALLAS KOHISTAN as created after the 2017 census. Table 1 spells PALAS with one L. Chitral and Kohistan lack the qualifiers needed to distinguish the five Table 1 rows. The polygons cannot be apportioned from names.
- SOUTH WAZIRISTAN appears once in Table 1 (p. 7) and as entry 35 in the list. Keep the single census label for this comparison. Check the effective boundary date before using any later split layer.
- MALAKAND DISTRICT appears on Table 1 p. 5. Malakand is also a division in the district list. [PBS Table 11, p. 18](https://www.pbs.gov.pk/wp-content/uploads/census_tables/tables/table_11_kp_districts.pdf#page=18) uses MALAKAND PROTECTED AREA as an area heading. It is not an additional district row in Table 1. Confirm geographic equivalence separately.
- TORGHAR has no clear label. No inference about its physical coverage or any former parent is justified. Verify treatment of merged areas using dated codes and boundary notes.

## Reverse comparison

Of 126 unique national names, 98 have no exact spelling match. Battagram, Chitral and Kohistan are discussed above. The other 95 are listed below in original order. These are unmatched to this provincial roster only. No province, error status or exclusion is inferred.

| Source row | shapeName |
|---:|---|
| 1 | Khuzdar |
| 2 | Khairpur |
| 3 | Shigar |
| 4 | Azad Kashmir |
| 6 | Sheikhpura |
| 7 | Islamabad Capital Territory |
| 8 | Chagai |
| 9 | Nushki |
| 10 | Qilla Abdullah |
| 11 | Quetta |
| 12 | Pishin |
| 13 | Kharan |
| 14 | Mastung |
| 15 | Ziarat |
| 16 | Qilla Saifullah |
| 17 | Gwadar |
| 18 | Kech |
| 19 | Panjgur |
| 20 | Zhob |
| 21 | Musakhel |
| 22 | Loralai |
| 23 | Sibi |
| 24 | Barkhan |
| 25 | Kohlu |
| 26 | Dera Bugti |
| 27 | Kalat |
| 28 | Jafarabad |
| 29 | Nasirabad |
| 30 | Jhal Magsi |
| 31 | Kachhi |
| 32 | Awaran |
| 33 | Lasbela |
| 34 | Karachi |
| 35 | Thatta |
| 36 | Tharparkar |
| 37 | Umerkot |
| 38 | Jamshoro |
| 39 | Dadu |
| 40 | Tando Muhammad Khan |
| 41 | Hyderabad |
| 42 | Tando Allahyar |
| 43 | Badin |
| 44 | Mirpurkhas |
| 45 | Matiari |
| 46 | Nawabshah |
| 47 | Sanghar |
| 48 | Naushehro Feroze |
| 49 | Qambar Shahdadkot |
| 50 | Jacobabad |
| 51 | Shikarpur |
| 52 | Ghotki |
| 53 | Sukkur |
| 54 | Kashmore |
| 55 | Rajanpur |
| 56 | Dera Ghazi Khan |
| 57 | Rahim Yar Khan |
| 58 | Bahawalpur |
| 59 | Bahawalnagar |
| 60 | Muzaffargarh |
| 61 | Multan |
| 62 | Lodhran |
| 63 | Vihari |
| 64 | Pakpattan |
| 65 | Khanewal |
| 66 | Layyah |
| 67 | Bhakkar |
| 68 | Mianwali |
| 69 | Attock |
| 70 | Rawalpindi |
| 71 | Chakwal |
| 72 | Jhelum |
| 73 | Khushab |
| 74 | Jhang |
| 75 | Sargodha |
| 76 | Mandi Bahauddin |
| 77 | Gujrat |
| 78 | Sialkot |
| 79 | Toba Tek Singh |
| 80 | Sahiwal |
| 81 | Kasur |
| 82 | Faisalabad |
| 83 | Lahore |
| 84 | Hafizabad |
| 115 | Diamer |
| 116 | Ghizer |
| 117 | Hunza |
| 118 | Gilgit |
| 119 | Nagar |
| 120 | Astore |
| 121 | Kharmang |
| 122 | Skardu |
| 123 | Ghanche |
| 124 | Okara |
| 125 | Narowal |
| 126 | Gujranwala |

## Official geometry and access

[PBS GIS](https://www.pbs.gov.pk/gis/) describes ArcGIS district layers and the census boundary freeze. Its 2023 administrative summary and district list linked above are PDF tables. No public 2023 KP district polygon download or documented vector service was verified. ArcGIS identifies software, not a distribution format. Vector format, CRS, exact freeze date, codes, availability, price and reuse rights remain unconfirmed.

[PBS dissemination terms](https://www.pbs.gov.pk/data-dissemination/) distinguish open tables requiring attribution from controlled map products. PBS mentions restricted block material and priced JPG/PDF map products. Neither establishes district vector release rights. PBS directs map dissemination through headquarters in Islamabad with approval and an MOU if required.

**Next inquiry, not submitted.** Use the [PBS data request form](https://www.pbs.gov.pk/data-request/) to ask headquarters for the district polygon layer used for 2023 KP Table 1, effective date, district codes, CRS, lineage, split and merger notes, fees, attribution and permissions for storage, derivatives and public web maps. Request written confirmation of any release terms before use.

**Provincial checks.** The [KP Revenue and Estate Department](https://revenue.kp.gov.pk/settlement-and-land-record-7-districts/) describes revenue-estate settlement in merged areas. The [KP open data strategy, p. 21](https://opendata.kp.gov.pk/kp-open-data-portal-strategy.pdf#page=21) describes formats, without identifying this layer. The [Agriculture GIS hub](https://agrigis.kp.gov.pk/) exposed no readable catalog in this review. No equivalent census-vintage public vector was verified through these sources.

No spatial classifications, geometry edits, alternative layers or Phase 2 work were performed.
