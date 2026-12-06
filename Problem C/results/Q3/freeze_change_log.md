# Problem 3 freeze history

On 2026-12-06 the full-paper review added nested experiment-level validation and track/date bootstrap checks to the five-category model. The fitted coefficients, paired contrasts and reference predictions reproduce the previous freeze. The factor model now records the natural-trial median group size by context.

The intensity results now record a 60-second window sensitivity check. The latency results include track-clustered distance contrasts among natural responders on the original and log time scales. The first-onset plot displays the full minute, and the output records the last observed first response in each arm. The original onsets, 48 latency predictions, bandwidths and behaviour flags reproduce the previous freeze. The hashed playback input and the two Q3 files consumed by Q4 use LF line endings to ensure their repository digests reproduce on Windows.

Rebuild with `q3_response_factors.py`, `q3_behavior_combinations.py`, `q3_response_intensity.py`, `q3_response_latency.py` and `q3_fidelity_onset.py` under `code/`. Then run `q4_effectiveness.py` and `q4_checks_plot.py` to refresh the downstream input digests and validate the scenarios. See the [full-paper review](../../audits/q3_full_paper_review.md).
