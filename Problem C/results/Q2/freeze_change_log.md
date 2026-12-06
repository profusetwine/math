# Problem 2 freeze changes

- 2026-12-05: Fit an SNR-inspired comparison on the same seven distance means and validation folds. Retained the original Hill ranges and intervals. Added natural-playback behaviour counts by Hill fidelity and at 200 m. The 256 m component comparison uses the already frozen component means.

- 2026-12-05: Added analytical Hill elasticities, a 0.30 threshold scenario, and the in-domain leader for each weight triple. The original fits, inputs and resampling scheme are retained. Reproduce with `python code/q2_propagation.py` from the Problem C directory.

- 2026-12-06: Ranked the farthest qualifying type within 4–256 m for every weight triple. At 0.70 the counts are 45 two-voice, 20 modulated and one with no qualifying type. The weight and threshold sweeps now store a missing range as JSON null. Added three ordered 100-row-block fits, isotonic interpolation on two distance scales and the call-type counts at 200 m. Fit parameters, conditional intervals and playback predictions were verified against the raw files. The Q2 JSON is written with LF line endings so the Q3 and Q4 input hashes match the repository copy. See the [full-paper review](../../audits/q2_full_paper_review.md).
