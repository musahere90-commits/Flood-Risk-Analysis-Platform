# Request for Khyber Pakhtunkhwa district polygons used in Census 2023

**Draft for review · Not submitted**  
Official channel: [Pakistan Bureau of Statistics data request form](https://www.pbs.gov.pk/data-request/)

## Request letter

**To:** Pakistan Bureau of Statistics  
**Subject:** Request for Census 2023 district boundary polygons for Khyber Pakhtunkhwa, Pakistan

Dear Sir or Madam,

I am developing the **AI-Powered Flood Risk Analysis Platform for KPK, Pakistan** for academic research into historical flooding and long-term flood susceptibility. I need consistent district boundaries to link historical records to census reporting areas, calculate district-level summaries and present reproducible research maps. The project does not issue live flood warnings.

Could PBS provide the authoritative district polygons used to compile the 2023 Population and Housing Census results for all of Khyber Pakhtunkhwa, including districts in the former merged areas, where applicable? I am requesting district boundaries and their supporting metadata only. I do not require household records, enumeration blocks or personal information.

### Published reference

The [PBS administrative summary dated 1 March 2023](https://www.pbs.gov.pk/wp-content/uploads/2020/07/Administrative-Units-2023.pdf) lists 35 districts in seven divisions for Khyber Pakhtunkhwa. Annex A reproduces the district names from [PBS Census 2023, KP Table 1](https://www.pbs.gov.pk/wp-content/uploads/census_tables/tables/table_1_kp_districts.pdf). Table 1 reports South Waziristan as a single district on page 7. These are reporting units. The number of polygon records and the effective date of the underlying geometry remain to be confirmed.

### Data and metadata requested

Please supply one available vector format, preferably **GeoPackage (.gpkg)**, **GeoJSON (.geojson)** or a **zipped ESRI Shapefile** with its attribute, index, projection and encoding files. Please retain the original geometry, identifiers and native coordinate system where possible.

Please include or identify the following documentation:

- **Identifiers:** Official district codes and names, province and division identifiers, a field dictionary and a crosswalk to the census reporting units where identifiers differ or a district spans multiple records.
- **Dates and lineage:** Boundary effective date, census freeze date, release version, date of revision, originating agency, source maps or notifications, and changes involving district creation, division, merger or renaming.
- **Spatial reference:** Coordinate reference system (CRS) name, EPSG identifier if assigned, datum, projection where applicable, coordinate units, axis order and CRS definition. Please include the source scale, positional accuracy and any simplification or known limitations if documented.

### Questions for PBS

1. Does the layer distinguish **Lower Chitral, Upper Chitral, Lower Kohistan, Upper Kohistan, Kolai Palas Kohistan and Torghar** as six separately identifiable district geometries? Please provide their district codes and explain any exceptions. Table 1 uses “Kolai Palas Kohistan” while the [administrative district list](https://www.pbs.gov.pk/wp-content/uploads/2020/07/List-of-Administrative-Districts-2023.pdf) uses “Kolai Pallas Kohistan”. Which spelling and identifier should be used for the spatial join?
2. How does the layer represent **South Waziristan** for Census 2023? If the available edition contains separate units, could you provide the census-era geometry or an official crosswalk with effective dates?
3. May I store and process the data for academic research, including spatial joins, reprojection of working copies and calculation of derived statistics? May I publish aggregate results and static maps in academic papers, reports and presentations?
4. May I display the boundaries and derived susceptibility maps on a public interactive website? Please distinguish permissions for rendered maps, vector tiles and downloadable geometry. What restrictions apply to redistribution of original or modified files, commercial use or later changes in project purpose?
5. Please provide the applicable licence, attribution wording, citation, required disclaimers and any separate permissions needed for publication or web display.
6. Can an individual researcher apply? Please advise on any forms, supporting documents, institutional endorsements, agreements, fees, academic concessions and payment procedures. What are the expected review time, delivery method and any access or retention limits?
7. Does the supplied geometry provide complete coverage of all 35 Census 2023 KPK districts without gaps or unintended overlaps? Please identify any exceptions or known limitations.

If the census polygons cannot be released, I would appreciate a metadata record, district code list, description of any supervised access option or referral to the appropriate custodian.

Thank you for considering my request.

Yours faithfully,  
[Applicant’s full name]  
[Research role and affiliation, if applicable]  
[Preferred contact email]

## Annex A — Requested district coverage

Names follow Table 1 in source order and retain its spelling. The generic DISTRICT suffix is omitted. Page numbers refer to the linked Table 1 PDF.

| PDF page | District names |
|---:|---|
| 1 | ABBOTTABAD, BAJAUR, BANNU |
| 2 | BATAGRAM, BUNER, CHARSADDA, DERA ISMAIL KHAN |
| 3 | HANGU, HARIPUR, KARAK, KHYBER, KOHAT |
| 4 | KOLAI PALAS KOHISTAN, KURRAM, LAKKI MARWAT, LOWER CHITRAL, LOWER DIR |
| 5 | LOWER KOHISTAN, MALAKAND, MANSEHRA, MARDAN, MOHMAND |
| 6 | NORTH WAZIRISTAN, NOWSHERA, ORAKZAI |
| 7 | PESHAWAR, SHANGLA, SOUTH WAZIRISTAN |
| 8 | SWABI, SWAT, TANK |
| 9 | TORGHAR, UPPER CHITRAL, UPPER DIR, UPPER KOHISTAN |

---

## Applicant checklist — for preparation only

- [ ] Complete the signature and verify the research description and intended publication plans.
- [ ] Prepare the subject, full name, email, company/location, contact number, mailing address and message shown on the [PBS form](https://www.pbs.gov.pk/data-request/). The form also displays a CNIC field. Keep identity numbers and personal documents out of this repository.
- [ ] Have Annex A and a brief research summary ready. If the message field cannot accommodate the full package, ask PBS how to supply the annex.
- [ ] If requested by PBS, prepare evidence of affiliation or independent research status, a supervisor or institutional letter where applicable, and a data handling plan. These are possible supporting materials, not established requirements.
- [ ] Confirm any terms, fees and official payment instructions directly with PBS before signing an agreement or paying. Retain the written response for the project’s source and permissions records.
