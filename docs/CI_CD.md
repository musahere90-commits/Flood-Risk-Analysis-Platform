# CI CD

The quality workflow runs on push, pull request and manual dispatch on Ubuntu 24.04. It has read-only repository permissions and no deployment step. Fixed release tags select [checkout](https://github.com/actions/checkout/releases/tag/v6.0.3), [setup-python](https://github.com/actions/setup-python/releases/tag/v6.2.0) and [setup-node](https://github.com/actions/setup-node/releases/tag/v6.4.0). Review tag updates before merging. CI installs GDAL utilities and requirements in the runner, checks dependencies, Python and JavaScript syntax, entry-point links and both suites. No separate lint or build configuration exists.

Only the public geoBoundaries snapshot is fetched for geographic tests. See [attribution](DATA_SOURCES.md). A provider failure or digest change stops CI. Do not change the pin as a workaround. No provider credentials or private citations are needed. Review the run and skipped-test reasons in Actions before release. No automated deployment is configured.
