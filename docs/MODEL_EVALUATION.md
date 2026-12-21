# MODEL EVALUATION

Metrics use held-out rows at a fixed exploratory threshold of 0.5. Confusion rows represent observed dry and flooded, columns represent estimated dry and flooded. Report precision, sensitivity, specificity, F1, accuracy, balanced accuracy, prevalence, sample count, ROC-AUC, trapezoidal PR-AUC and average precision. Undefined positive prediction precision uses zero. Missing classes block a fold. Inspect PR performance and the class distribution before interpreting accuracy.

Curves use at most 101 display points. Areas use the complete curve. Probability-output estimators have Brier and quantile calibration diagnostics (up to eight bins). These describe the sample distribution. SVM uses a monotone sigmoid of the decision margin for ranking and skips Brier and calibration. No annual probability interpretation is supported.

Model comparison is limited to identical dataset bytes and training/test assignments. Diagnostics pool held-out predictions. They are conditional on the sampling design and are not independent temporal validation. No empirical scientific score is available for Swat.
