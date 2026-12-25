# Where the Bayesian network numbers come from

All values are in `core/bayes_net.py`. We read the tables on 25 December 2026.
**Before the demo, open each paper and check the numbers yourselves.**

## How common each factor is

| Value | Number | Source |
|---|---|---|
| Low income | 0.254 | IDHS 2017 analysis, Table 1: "extremely poor" 25.4% [1] |
| Short mother (< 150 cm) | 0.528 | Permatasari et al. 2025, Table 2: 167 of 316 [2] |
| No exclusive breastfeeding | 0.459 | Torlesse et al. 2016, Table 2: 1 − 0.541 (children 0–5 months) [3] |
| Unimproved latrine | 0.389 | Torlesse et al. 2016, Table 1: 1 − 0.611 [3] |
| Untreated drinking water | 0.100 | Torlesse et al. 2016, Table 1: 1 − 0.900 [3] |
| Low birth weight, if low income | 0.081 | IDHS 2017 analysis, Table 1: 306 of 3,794 [1] |
| Low birth weight, if not | 0.063 | IDHS 2017 analysis, Table 1: (1,006 − 306) of (14,918 − 3,794) [1] |
| Overall stunting | 0.198 | SSGI 2024, national [4] |

## How strongly each factor raises the odds of stunting

| Factor | Odds ratio | Source |
|---|---|---|
| Low birth weight | 2.55 | Titaley et al. 2019, Table 2, adjusted (95% CI 2.05–3.15) [5] |
| Short mother | 3.32 | Permatasari et al. 2025, Table 3, urban, adjusted [2] |
| No exclusive breastfeeding | 1.85 | Permatasari et al. 2025, Table 2, urban + rural, not adjusted (1.15–4.67) [2] |
| Bad latrine AND untreated water | 3.47 | Torlesse et al. 2016, abstract, adjusted (1.73–7.28) [3] |
| Low income | 1.43 | Calculated from Titaley et al. 2019, Table 1 (below) [5] |

**Low income.** The paper compares the poorest with the *richest* families (OR 1.74), but our
question compares the poorest with *everyone else*. From Table 1: poorest 1,465 stunted and
2,120 not; the others 6,851 stunted and 14,221 not.
OR = (1,465 / 2,120) / (6,851 / 14,221) = 1.43.

**Latrine and water.** In the paper, a bad latrine alone (OR 1.27, P = 0.06) and untreated water
alone (OR 0.89, P = 0.70) were not statistically significant. So they only count together.

## Weak points to mention in the demo

- Permatasari et al. is a small study (316 children). Its printed interval for the short-mother
  OR (1.202–3.051) doesn't contain the OR itself (3.321), so the paper probably has a typing
  mistake. Consider finding a stronger source.
- The numbers come from different surveys, years and age groups, and none is from Jeneponto.
- We assume the factors don't strengthen or weaken each other.
- **Left out:** short mother → low birth weight, and low income → bad latrine or water. These
  links are likely real, but we found no usable number, and we don't invent any.
- The risk-level limits (19.8% and 39.6%) are our own design choice, not medical limits.

## Papers

1. Maternal Characteristics and Socio-Economic Factors as Determinants of Low Birth Weight in
   Indonesia: Analysis of 2017 IDHS (2022). *IJERPH*, 19(21), 13892. https://doi.org/10.3390/ijerph192113892
   (**not in the proposal's reference list: add it to the report**)
2. Permatasari et al. (2025). *BMC Nutrition*, 11, 93. https://doi.org/10.1186/s40795-025-01074-6
3. Torlesse et al. (2016). *BMC Public Health*, 16, 669. https://doi.org/10.1186/s12889-016-3339-8
4. Badan Kebijakan Pembangunan Kesehatan (2025). SSGI 2024 (number taken from the proposal).
5. Titaley et al. (2019). *Nutrients*, 11(5), 1106. https://doi.org/10.3390/nu11051106

WHO height tables: https://www.who.int/tools/child-growth-standards/standards/length-height-for-age
