# Phase 4 Final Independent Audit

**Audit scope:** Current Phase 4 source, saved results, reports, and notebook
**Audit mode:** Read-only; no analysis, notebook, data, JSON, or existing report files were changed
**Overall verdict:** **PASS WITH CONDITIONS**

## Follow-up status (2026-12-02)

The original M1 finding below recorded a notebook synchronization gap at the
time of that audit. It has since been resolved in the saved
`notebooks/03_DiD_Analysis.ipynb`: the notebook now states that the design has
one treated and one comparison region (two independent assignment units), and
includes all three outlet-level bootstrap sensitivities with 9,999 valid draws,
the null-range limitation, and the non-causal interpretation. The current
notebook, `did_results.json`, and `did_wild_cluster_bootstrap.json` agree on
these points. The assignment-level causal limitation remains unchanged.

## Summary verdict

The generator, analysis source, JSON results, and Phase 4 Markdown reports correctly identify the region-level treatment assignment, distinguish outlet-clustered regression results from outlet-level bootstrap sensitivities, and limit interpretation to descriptive/associational estimates. They do not present the null-distribution quantiles as effect confidence intervals.

At the time of the original audit, the saved notebook was not synchronized
with the final review: it contained the conventional DiD estimate and some
cautionary language, but did not state the one-treated/one-comparison-region
design or show the three bootstrap sensitivities. The follow-up above records
that this documentation gap has since been corrected in the saved notebook.

No evidence supports reliable causal inference. Phase 4 can be treated as a
**documented descriptive analysis**. The original audit found a report-and-
notebook synchronization gap, which the dated follow-up records as resolved.

## Findings

### Critical

**None identified.** The current reports and JSON do not claim reliable causal effects, and the synthetic-truth metadata is not read by the observed analysis.

### Major

#### M1 — Saved notebook omits the current assignment-design and bootstrap findings

This finding describes the saved notebook at the time of the original audit;
its current status is recorded below.

**Evidence**

- At that time, `notebooks/03_DiD_Analysis.ipynb`, cell 1 (`b66675d4`), ran `src/did_analysis.py` and loaded `did_results.json`, but the notebook had no source or saved output for `webb_six_point_hc2`, `rademacher_hc2`, `null_distribution`, or `independent_assignment_unit_count`.
- Cell 8 (`aa6fccc4`) then said: “Outlet-clustered confidence intervals account for repeated outlet observations.” It did not explain that treatment is assigned at the region level or that outlet clustering is below that assignment level.
- Cell 10 (`67fbca0e`) limited causal interpretation on parallel-trends grounds but did not mention one treated and one comparison region.
- Cell 16 (`007c8da2`) noted 22 outlets and cautious outlet-clustered inference but omitted the count of independent assignment units.
- The displayed conventional estimate in cell 9 matched the JSON, but the saved notebook did not show the current bootstrap results or the key assignment-level caveat.
- By contrast, `reports/DID_ANALYSIS_REPORT.md:6-16,40-61`, `reports/PHASE_4_REVIEW_REPORT.md:23-25,48-64`, and `reports/PHASE_4_PROGRESS_REPORT.md:58-66` disclose these limitations.

**Status:** This finding described the notebook at the time of the original
audit. The 2026-12-02 follow-up records that the saved notebook now includes
the assignment-unit limitation and all three sensitivity results, with the
null-range and non-causal caveats.

#### M2 — Bootstrap sensitivities use outlet-level sign assignments despite region-level treatment

**Evidence**

- `src/generate_synthetic_data.py:61-72,129-152` creates 11 treatment-region and 11 comparison-region outlets and derives each outlet’s treatment indicator from `region_group`.
- `src/did_analysis.py:56-125` records two assignment units total, one per group, and 11 outlets in each region.
- `src/did_analysis.py:399-403,476-478` generates independent wild weights at the outlet-cluster level for 22 outlets.
- `reports/did_wild_cluster_bootstrap.json:4-16,74-80` and `reports/did_results.json:499-513,575-588` correctly label these as sensitivities and state that outlet-level sign flips do not reproduce the region-level assignment.

The 22-cluster calculations are not a substitute for inference at the treatment-assignment level. The reports appropriately avoid presenting their p-values as reliable causal tests; they must remain explicitly sensitivity-only.

### Minor

#### m1 — Historical dataset immutability cannot be independently proven from the current workspace

The audit was read-only, and `src/did_analysis.py` reads the cleaned panel while writing outputs under `reports/` and `reports/charts/`. The prior Phase 4 reports state that raw and processed data were unchanged. However, the workspace has no Git history or before-audit checksums available here, so this audit cannot independently establish whether those datasets were modified before this audit. No evidence of dataset modification was found in the files inspected.

#### m2 — Reproducibility is seeded and documented, but the saved reports do not retain a repeat-run comparison artifact

`src/did_analysis.py:21-22,441-478` fixes the replication count and seeds, and the JSON records the per-method seeds, draw counts, and p-values. The reports state that the results are reproducible. The reviewed artifacts do not contain the output hashes or a separate repeat-run comparison record, so the reproducibility claim is supported by deterministic configuration and reported validation rather than a durable audit record embedded with the results.

## Verification by requested topic

1. **Treatment assignment:** Verified as `region_group`; one treated region and one comparison region, 11 outlets each. See `src/generate_synthetic_data.py:61-72,129-152`; `reports/did_results.json:40-65`.
2. **Independent units:** The reviewed reports do not call the 22 outlets 22 independent treatment assignments. They correctly count two region-level assignment units. The bootstrap calculation itself does assign weights independently across 22 outlet clusters, but is labelled sensitivity-only and explicitly disclaimed as treatment-level causal inference.
3. **Inference labels:** The Markdown reports distinguish conventional outlet-clustered regression inference from wild-bootstrap sensitivity p-values. The original audit found this distinction incomplete in the notebook; the 2026-12-02 follow-up records the correction.
4. **Null ranges:** The JSON sets `null_distribution_quantiles_are_confidence_intervals` to `false` and `confidence_interval_implemented` to `false`. The Markdown reports call them null-distribution ranges, not effect confidence intervals. The original audit found that these ranges were absent from the notebook; the follow-up records that the notebook now includes the limitation.
5. **Bootstrap methods and draws:** Source, JSON, and reports agree on unadjusted Rademacher (seed 20261130), HC2 Rademacher (20261131), and HC2 Webb six-point (20261132). Each reports 9,999 valid and zero invalid draws, zero exceedances, and p=0.0001 using `(exceedances + 1)/(valid draws + 1)`. The bootstrap covariance is checked against the conventional observed standard error (`src/did_analysis.py:354-384,441-478`). Notebook coverage was incomplete at the time of the original audit; the follow-up records the correction.
6. **Parallel trends:** The report gives the unweighted pre-trend p=0.0556 and weighted p=0.0515, describes the evidence as concerning, and says bootstrap inference cannot repair a failed assumption (`reports/DID_ANALYSIS_REPORT.md:36-38,67-69`; `reports/PHASE_4_REVIEW_REPORT.md:64`). A non-significant test is not treated as proof of parallel trends.
7. **Synthetic-truth metadata:** The observed analysis reads `historical_did_clean.csv`; no truth-metadata file is loaded in the reviewed analysis code or notebook. The generator contains programmed mechanisms, but those are not used as observed-analysis inputs (`src/generate_synthetic_data.py:129-152`; `src/did_analysis.py:590-649`; notebook cell 1).
8. **Notebook/JSON/report consistency:** At the time of the original audit, the displayed conventional coefficients in notebook cell 9 agreed with `did_results.json`, but the notebook lacked current assignment-unit counts and bootstrap results. The 2026-12-02 follow-up records that the saved notebook now includes these findings.
9. **Causal interpretation:** JSON and reports explicitly state that one treated and one comparison region make reliable treatment-level causal inference unidentifiable, and that results are descriptive/associational (`reports/did_results.json:499-513,575-588`; `reports/DID_ANALYSIS_REPORT.md:4,16,34,59-74`). The original audit found the notebook caveat narrower; the 2026-12-02 follow-up records that the limitation is now included.
10. **Dataset changes:** No raw or processed dataset was changed during this audit. Prior changes cannot be independently audited without a version-control baseline or pre-existing checksums; see m1.

## Updated result context

The conventional unweighted no-show DiD coefficient is **-0.014464** (-1.446 percentage points), with conventional outlet-clustered 95% CI **[-0.019304, -0.009623]**. The three outlet-level bootstrap sensitivity p-values are **0.0001**, each with 9,999 valid draws and zero exceedances. Those p-values and conventional intervals are not reliable treatment-level causal evidence for this design.

## Remaining corrections and completion status

- **Notebook synchronization:** The 2026-12-02 follow-up records that the saved notebook has been updated with the assignment-unit limitation and current bootstrap sensitivity reporting. The original audit's M1 finding is resolved.
- Keep all outlet-level bootstrap results labelled sensitivity-only; do not infer treatment-level causality from them.
- Do not describe the null-distribution ranges as confidence intervals.
- Preserve the concerning parallel-trends limitation and the non-causal interpretation.
- Historical raw/processed-data immutability remains unverified in the absence of a pre-audit baseline; this audit itself made no such changes.

**Can Phase 4 be considered complete as a documented descriptive analysis?** **Yes, with conditions:** the reports, JSON, and updated notebook form a well-qualified descriptive analysis. The notebook synchronization finding M1 has been resolved as recorded in the follow-up. Historical raw/processed-data immutability remains unverified without a pre-audit baseline. This audit makes no recommendation about real-world implementation or business impact.
