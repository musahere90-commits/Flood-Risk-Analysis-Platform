# ML MODEL REGISTRY

Each job has an ml- prefix and a random 32-digit hexadecimal suffix. New versions receive fresh IDs. The directory data/processed/ml/{datasets,models,events,maps}/{id} contains record.json and sha256 plus any checked TIFFs. Version 1 covers the JSON schema. Job markers are held separately in data/processed/api-jobs. Commit by renaming a private staging directory. Duplicate identifiers, linked paths, unrecognized assets and changed digests are rejected. Each category supports up to 100 records, each bounded to 8 MB per file. Back up related records as a unit.

The model JSON contains numeric arrays, ordered predictors, training-only scales, dataset checksum, parameters, fold assignments, software versions, diagnostics and limitations. No pickle or joblib loader is used. Loading uses known numerical operations with bounded tree traversal. No artifact-upload endpoint exists. A matching digest detects accidental changes but cannot authenticate a compromised local filesystem. Restrict write access and verify independent pins before activation.

## External review

A completed training run remains EXPERIMENTAL. Neither cross-validation nor the HTTP client can award scientific validity. Reserve a geographic holdout, preregister acceptance criteria, confirm label provenance, check coverage and test independent evidence. Only after that review may a trusted operator prepare data/interim/ml-review.json. Required fields are model, model_sha256, dataset_sha256, reviewer, independent_evidence, rationale, decision APPROVED, minimum_balanced_accuracy, minimum_recall and thresholds. Include a documented basis for the four class boundaries. Do not choose criteria after reading the results.

Set FLOOD_ML_REVIEW_SHA256 to the independently verified digest and restart. Activate through ML Research. The server checks holdout mode, metrics, evidence fields, cuts and pins. Review content remains a human responsibility. Activation and deactivation are append-only events. A changed review invalidates the prior activation. The active designation permits retrospective research mapping only.
