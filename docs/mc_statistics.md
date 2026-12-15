# Monte Carlo statistics for the RAPN revision

The existing CSV/JSON run records remain available. `stats.json` and `grouped_stats.csv`
now contain pointwise 95% Wilson intervals for success, failure, timeout and deadlock
rates **per exact parameter configuration**. HTML shows success intervals and timing.
Intervals assume independent repetitions with a common probability; they are not
simultaneous confidence bands or a test of differences between architectures.
Mixed-grid summaries and parameter-effect plots remain descriptive; no pooled
binomial interval is assigned to heterogeneous configurations.

## Recommended for the paper

- Report successes / repetitions and the success interval for each compared fixed
  configuration. Even 0/n and n/n have nonzero uncertainty. Ten repetitions validate
  the pipeline, not final scientific precision. Wilson reference:
  https://www.itl.nist.gov/div898/handbook/prc/section2/prc241.htm
- Report delivered samples across **all runs**, including failures, using mean,
  sample standard deviation, median and P05/P95. These describe partial mission
  utility. The same statistics are available for each numeric reported energy or
  distance metric, per configuration, in HTML and `reported_metrics_by_configuration`
  in `stats.json`. Missing/non-numeric/non-finite values are excluded with counts.
- Use `mean_successful_final_time` and successful median/P95 to discuss completion
  time; the legacy `final_time` summary includes failures and timeouts. No successful
  runs means null / N/A, never a zero completion time. P95 is a percentile, not a CI.
- For computation cost report mean/median/P95 worker wall time in seconds, resolved
  worker count and `execution_elapsed_seconds`. Worker wall time includes model
  loading and execution. Summed worker wall times are neither process CPU time nor
  parallel campaign elapsed time. The latter field covers one MC scenario, setup,
  execution and live reporting, excluding final exports/plots. Hardware/OS/Python
  and profiling flags are recorded in `runtime_metadata`; record exact CPU model
  separately if the platform processor field is empty.

Sample SD uses n-1 and is unavailable for n<2; legacy `std_final_time` retains its
population convention for compatibility. No CI on continuous metric means is claimed.
Timeouts are censored outcomes, not successful completion times. CI widths do not
correct model errors, parameter confounding, dependence between runs or lack of
physical validation. Compare E4 as complete designs; use matched E5 for team size.

Historical run records can be reanalysed, but elapsed scenario time and missing
runtime metadata cannot be reconstructed reliably. Keep historical and corrected
model campaigns separate and record source versions when producing new results.
