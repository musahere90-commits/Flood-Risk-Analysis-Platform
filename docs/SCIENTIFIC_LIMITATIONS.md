# Reading FloodScope results

FloodScope is an independent research and portfolio application. Use the relevant public authorities for emergency warnings.

## What the rainfall map represents

CHIRPS monthly precipitation estimates are sampled at native 0.05° cell centres inside the provisional 2019 Swat polygon. The mean gives each selected centre equal weight. SVG clipping changes the display at the edge of the district. It does not apply fractional area weights or create finer measurements.

For August 2022 the 193 included centres had 0% NoData. Mean rainfall was 180.83 mm, median 165.30 mm and range 63.05–303.67 mm. The distribution counts cells in the same seven colour classes as the map. Colours use each preview's own minimum and maximum. Use numerical values for comparisons across products.

One month cannot establish storm intensity, seasonal or annual rainfall, a climate trend or flood probability. Annual totals require twelve valid months. The configured June–September season has only August. There is no qualified anomaly baseline. Missing observations remain missing.

## Interpreting readiness

- Operational means the application responds. Registration means a source receipt exists. Validation covers specific product checks. A verified checksum can belong to an incomplete analysis.
- Nominal SRTM coverage describes configured tile footprints. Actual elevations, slope, aspect and voids require genuine raster pixels. Terrain describes physical conditions.
- River length and proximity depend on source scale, coverage and clipping. A missing network provides no evidence of river absence.
- Citation counts can include overlapping reports. District descriptions cannot be placed at invented coordinates. None of the eight current observations supplies independently verified event coordinates.
- The exploratory MCDA weights and class thresholds are provisional and uncalibrated. Every positively weighted indicator and minimum coverage gate must pass. Susceptibility describes relative physical conditions. It is neither a probability nor a forecast.
- Risk requires suitable hazard, exposure and vulnerability evidence. Missing evidence cannot be assigned a zero value. Accuracy claims require independent geolocated validation and a defensible sampling strategy.

See [analysis methods](phase-2-4.md), [screening methods](phase-2-5.md) and [provenance](DATA_SOURCES.md).
