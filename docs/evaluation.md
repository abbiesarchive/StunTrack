# Evaluation

Created by `python scripts/evaluate.py`. Don't edit the numbers by hand.

## 1. Logic rules vs the dataset (target 100%)

Tested on 27,638 children.

| Comparison | Same status |
|---|---|
| Our HAZ, measuring position unknown | 99.19% |
| After allowing for WHO's 0.7 cm lying/standing correction | 99.95% |

The dataset doesn't record the measuring position. In the second row we inferred it from
the dataset's own z-score, so it explains the differences but isn't an independent test.
In the app we ask for the position.

## 2. KNN without height

Trained on 22,110 children, tested once on 5,528 others.

| Method | accuracy | precision | recall | f1 | f2 | tp | fp | fn | tn |
|---|---|---|---|---|---|---|---|---|---|
| Always 'not stunted' (baseline) | 0.859 | 0.000 | 0.000 | 0.000 | 0.000 | 0 | 0 | 778 | 4750 |
| Weight-for-age z < -2 (baseline) | 0.885 | 0.608 | 0.518 | 0.559 | 0.534 | 403 | 260 | 375 | 4490 |
| KNN majority vote (K=7, euclidean) | 0.884 | 0.647 | 0.382 | 0.480 | 0.416 | 297 | 162 | 481 | 4588 |
| KNN used in the app (K=7, manhattan, at least 2 votes) | 0.820 | 0.409 | 0.623 | 0.494 | 0.564 | 485 | 701 | 293 | 4049 |
| KNN WITH height (leakage check only) | 0.971 | 0.975 | 0.814 | 0.887 | 0.842 | 633 | 16 | 145 | 4734 |

- Majority-vote KNN beats "always not stunted" on recall, but **not** the simple
  weight-for-age rule. We report this as it is.
- Because a missed child is the worst mistake, the app warns with fewer votes. This finds
  more stunted children but gives more false alarms. The setting was chosen by F2 (recall
  counts more) using only the training data.
- KNN with height is much better only because the label is calculated from height (leakage).

**Majority vote, 5-fold cross-validation on the training data**

| k | metric | accuracy | precision | recall | f1 | f2 |
|---|---|---|---|---|---|---|
| 3 | euclidean | 0.868 | 0.545 | 0.375 | 0.444 | 0.399 |
| 5 | euclidean | 0.878 | 0.609 | 0.376 | 0.465 | 0.407 |
| 7 | euclidean | 0.882 | 0.641 | 0.371 | 0.47 | 0.405 |
| 3 | manhattan | 0.867 | 0.539 | 0.379 | 0.445 | 0.403 |
| 5 | manhattan | 0.878 | 0.608 | 0.375 | 0.463 | 0.405 |
| 7 | manhattan | 0.881 | 0.633 | 0.367 | 0.464 | 0.4 |

**All vote limits we tried**

| k | metric | min_votes | accuracy | precision | recall | f1 | f2 |
|---|---|---|---|---|---|---|---|
| 3 | euclidean | 1 | 0.754 | 0.316 | 0.641 | 0.424 | 0.532 |
| 3 | euclidean | 2 | 0.868 | 0.545 | 0.375 | 0.444 | 0.399 |
| 5 | euclidean | 1 | 0.688 | 0.273 | 0.73 | 0.397 | 0.546 |
| 5 | euclidean | 2 | 0.847 | 0.461 | 0.526 | 0.492 | 0.512 |
| 5 | euclidean | 3 | 0.878 | 0.609 | 0.376 | 0.465 | 0.407 |
| 7 | euclidean | 1 | 0.631 | 0.245 | 0.781 | 0.373 | 0.544 |
| 7 | euclidean | 2 | 0.815 | 0.399 | 0.615 | 0.484 | 0.555 |
| 7 | euclidean | 3 | 0.869 | 0.537 | 0.487 | 0.511 | 0.496 |
| 7 | euclidean | 4 | 0.882 | 0.641 | 0.371 | 0.47 | 0.405 |
| 3 | manhattan | 1 | 0.759 | 0.321 | 0.641 | 0.428 | 0.534 |
| 3 | manhattan | 2 | 0.867 | 0.539 | 0.379 | 0.445 | 0.403 |
| 5 | manhattan | 1 | 0.689 | 0.274 | 0.729 | 0.398 | 0.547 |
| 5 | manhattan | 2 | 0.843 | 0.453 | 0.531 | 0.489 | 0.513 |
| 5 | manhattan | 3 | 0.878 | 0.608 | 0.375 | 0.463 | 0.405 |
| 7 | manhattan | 1 | 0.635 | 0.248 | 0.783 | 0.377 | 0.547 |
| 7 | manhattan | 2 | 0.813 | 0.395 | 0.618 | 0.482 | 0.555 |
| 7 | manhattan | 3 | 0.868 | 0.535 | 0.484 | 0.508 | 0.494 |
| 7 | manhattan | 4 | 0.881 | 0.633 | 0.367 | 0.464 | 0.4 |

## 3. Bayesian network

Baseline risk p0 = 0.0639, calibrated so the overall
P(Stunting) = 19.8% (SSGI 2024: 19.8%).

| Factor | Published OR | Network OR |
|---|---|---|
| Low birth weight | 2.55 | 2.55 |
| Short mother | 3.32 | 3.32 |
| No exclusive breastfeeding | 1.85 | 1.85 |
| Bad latrine, when water is untreated | 3.47 | 3.47 |
| Low income | 1.43 | 1.43 |

These match by construction: it shows we coded the table correctly, not that the network
predicts well.

**15 written scenarios** (the last column is for the team to fill in against the papers)

| # | Factors present | Risk | Level | Checked by team |
|---|---|---|---|---|
| 1 | none | 6.4% | low |  |
| 2 | LowBirthWeight | 14.8% | low |  |
| 3 | ShortMother | 18.5% | low |  |
| 4 | NoExclusiveBreastfeeding | 11.2% | low |  |
| 5 | LowIncome | 8.9% | low |  |
| 6 | UnimprovedLatrine | 6.4% | low |  |
| 7 | UntreatedWater | 6.4% | low |  |
| 8 | UnimprovedLatrine, UntreatedWater | 19.2% | low |  |
| 9 | LowBirthWeight, ShortMother | 36.6% | medium |  |
| 10 | ShortMother, NoExclusiveBreastfeeding | 29.5% | medium |  |
| 11 | LowBirthWeight, NoExclusiveBreastfeeding | 24.4% | medium |  |
| 12 | LowBirthWeight, UnimprovedLatrine, UntreatedWater | 37.7% | medium |  |
| 13 | ShortMother, UnimprovedLatrine, UntreatedWater | 44.0% | high |  |
| 14 | LowBirthWeight, ShortMother, NoExclusiveBreastfeeding | 51.7% | high |  |
| 15 | LowBirthWeight, ShortMother, NoExclusiveBreastfeeding, UnimprovedLatrine, UntreatedWater, LowIncome | 84.1% | high |  |

**Early warning recall: not measured.** This needs children with known risk factors AND a
later height measurement. The Jeneponto data has neither, so we can't claim a number.

## 4. K-means priority groups

**The risk answers here are simulated** (HAZ is real), because the dataset has no family
risk factors. See `scripts/train_kmeans.py`.

| K | Inertia | Silhouette | Silhouette of random groups |
|---|---|---|---|
| 2 | 1911.7 | 0.398 | -0.001 |
| 3 | 1319.0 | 0.393 | -0.014 |
| 4 | 1090.9 | 0.39 | -0.017 |
| 5 | 865.2 | 0.354 | -0.034 |
| 6 | 726.9 | 0.354 | -0.041 |
| 7 | 623.9 | 0.368 | -0.05 |
| 8 | 541.1 | 0.372 | -0.053 |

Elbow method suggests K = 3; the best silhouette is at K = 2. The app uses K = 3
because the proposal needs three groups that cadres can act on: urgent, watch, routine.

| Group | Centre: risk | Centre: HAZ | Children | Stunted |
|---|---|---|---|---|
| urgent | 0.33 | -1.77 | 433 | 31% |
| watch | 0.12 | -1.54 | 795 | 12% |
| routine | 0.17 | 0.24 | 272 | 0% |

K-means doesn't follow the medical limit of -2 exactly. So the app adds one safety rule: a
stunted child is always urgent, and only stunted children are urgent.

## 5. Route search

30 random homes to the nearest puskesmas, on 3,272 intersections.

| Method | Mean distance (m) | Shortest route found | Mean nodes expanded | Mean max frontier | Mean time (ms) |
|---|---|---|---|---|---|
| A* | 3498 | 30/30 | 39 | 14 | 0.60 |
| UCS | 3498 | 30/30 | 146 | 19 | 0.09 |
| Greedy | 3871 | 10/30 | 17 | 14 | 0.34 |
| BFS | 4464 | 7/30 | 154 | 32 | 0.05 |

A* expands fewer nodes than UCS with the same distance, but each step costs more because it
calculates straight-line distances to the puskesmas.

## 6. Whole website

TODO (team): usability test with 3-5 people. Note the time per task and the short
questionnaire, compared with looking up the WHO table by hand.
