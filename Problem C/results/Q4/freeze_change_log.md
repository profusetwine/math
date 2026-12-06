# Problem 4 freeze history

- 2026-12-06. The third-question review added validation and sensitivity fields to the behaviour and latency inputs. Rebuilt the 45 scenarios and 45 sensitivity cells. Only the two input digests changed. The 100 m baseline comes from the five-category model, while Table 9 uses the latency smoother for its 60 s endpoint.

- `a08b6eb`: independent English manuscript and initial Q2/Q3-based scenario grid. Only the guide's page-27 checklist had been consulted.
- After reading both full references: added conditional-independent count estimates, group-size and equal-context sensitivity. No baseline radii or scenario probabilities were replaced. `q4_checks_plot.py` separately freezes whole-experiment prediction checks and the sample-size benchmark in `checks.json`, and renders the 45-cell figure from `frozen_numbers.json`. Run `code/q4_effectiveness.py` first, then `code/q4_checks_plot.py`.
