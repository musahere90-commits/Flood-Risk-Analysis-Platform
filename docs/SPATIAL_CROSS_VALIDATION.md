# SPATIAL CROSS VALIDATION

Native grid indices define nonoverlapping square blocks. The default side is four cells, approximately 0.2 degrees, and three folds. Use 2–40 cells and 2–5 folds. GroupKFold keeps each block or supplied geographic group together. Holdout mode fits only on remaining groups and never refits on the reserved group. Other modes refit the final estimator on the full eligible sample after out-of-fold evaluation.

Before fitting each fold, exclude the test cells and the eight immediately adjacent cell positions from training. Both partitions need at least four rows and both classes. Matrix identifiers and locations must be unique. The fold manifest contains actual training and test IDs. Comparisons require matching partition and dataset digests. Coordinates, target, labels and record IDs are excluded from predictors. Exact target copies and binary complements are rejected.

The one-cell buffer does not estimate the spatial dependence range. Determine defensible block dimensions from hydrology and autocorrelation. Review basin boundaries, correlated events, proxy leakage, period overlap and survey selection independently. No random neighbour split or temporal transfer claim is provided. Once inspected for model selection, a holdout needs separate external confirmation.
