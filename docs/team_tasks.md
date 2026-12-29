# StunTrack: progress and plan

Last updated: 29 December 2026. Demo: week 16 (mid-January 2027).

**3 of 12 parts are on `main`.** When your part is merged, change its box to `[x]`.

A full working version is on the `raw-data` branch. **Keep it as a reference: don't delete or merge
it.** We bring the project to `main` in small pull requests (PRs), so everyone understands their
own part. The dates are suggestions, so tell the others if yours doesn't work.

## Progress

| Done | # | Part | Who | By | Needs |
|---|---|---|---|---|---|
| [x] | 1 | WHO z-score (PR #2) | Abbie | done | - |
| [x] | 2 | Status rules (PR #3) | Abbie | done | - |
| [x] | 3 | Data cleaning (PR #4) | Abbie | done | - |
| [ ] | 4 | KNN | Abbie | **next** | - |
| [ ] | 5 | Road map + A* search | Abbie | 2 Jan | - |
| [ ] | 6 | Bayesian network + sources | Chelsea | 2 Jan | - |
| [ ] | 7 | K-means + home page | Reinna | 3 Jan | - |
| [ ] | 8 | Screening page (form + status) | Chelsea | 4 Jan | - |
| [ ] | 9 | Advice rules | Chelsea | 5 Jan | - |
| [ ] | 10 | Posyandu map page + priority list page | Abbie, Reinna | 6 Jan | 5, 8 |
| [ ] | 11 | Put everything together | Abbie + Chelsea | 8 Jan | 4-10 |
| [ ] | 12 | Evaluation + README | Abbie | 9 Jan | 11 |

**If a part isn't ready on its date,** anyone who is free brings it over from `raw-data`, so nobody
has to wait.

## Abbie

- [ ] **KNN:** `core/knn_model.py`, `scripts/train_knn.py`, `models/knn.joblib`,
      `models/knn_results.json`, `tests/test_knn_model.py`
- [ ] **Road map + A\*:** `core/astar.py`, `core/road_graph.py`, `scripts/build_graph.py`,
      `data/jeneponto_drive.graphml`, `data/processed/posyandu_coords.csv`,
      `data/processed/puskesmas_coords.csv`, `tests/test_astar.py`, `tests/test_road_graph.py`
- [ ] **Posyandu map page:** `pages/2_Cari_Posyandu.py`, and `load_map` in `ui.py`
- [ ] **Put everything together** (with Chelsea): show KNN, risk, advice and priority on the
      screening page, and add `tests/test_app.py`. Also `scripts/train_kmeans.py`,
      `models/kmeans.joblib` and `data/processed/simulated_screenings.csv` (needs parts 6 and 7).
- [ ] **Evaluation + README:** `scripts/evaluate.py`, `docs/evaluation.md`, `README.md`
- [ ] **Put the app online** and test it on a phone.
- [ ] **Confirm posyandu locations.** Only 210 of 588 have their own, and none is confirmed yet.

## Chelsea

- [ ] **Bayesian network:** `core/bayes_net.py`, `tests/test_bayes_net.py`, `docs/cpt_sources.md`.
      Start here, because other parts wait for it.
- [ ] **Check every number** in `docs/cpt_sources.md` against its paper. The short-mother odds ratio
      (3.32) is outside the interval printed in the same paper (1.202-3.051), so look for a better
      source. Add paper 1 to the report's references.
- [ ] **Screening page:** `pages/1_Skrining_Anak.py` and `ui.py`. Start with only the form and the
      status.
- [ ] **Advice rules:** the rest of `core/rules.py` and `tests/test_rules.py`
- [ ] **Check the 15 scenarios** in `docs/evaluation.md` (after part 12). Write your notes in
      `docs/scenario_checks.md`, because `evaluate.py` rewrites `evaluation.md` on every run.

## Reinna

- [ ] **K-means:** `core/kmeans.py`, `tests/test_kmeans.py`
- [ ] **Home page:** `app.py` (title, short explanation, disclaimer). Write the disclaimer in
      `app.py` for now, and add each page link once that page exists.
- [ ] **Priority list page:** `pages/3_Prioritas_Kader.py`. Start after Chelsea's page is merged,
      then add the texts you need to `ui.py`. The list stays empty until part 11.
- [ ] **User test** with 3-5 people (after part 11). Write the time per task and their answers in
      `docs/usability_test.md`. The proposal promises this, so someone must finish it at least one
      week before the demo.

Optional: check 3 z-scores by hand and add them to `tests/test_zscore.py`, or show the normal (WHO
median) height on the result page.

## How to do a part

```bash
git switch main
git pull
git switch -c feat/short-name                              # your own branch, never main
git restore --source origin/raw-data -- path/to/file.py    # bring a file over
# read it line by line, and change what you want
pytest                                                     # must pass before you push
git add path/to/file.py
git commit -m "Say what you changed"
git push -u origin feat/short-name
```

First time only: `python -m venv .venv`, turn it on (Mac: `source .venv/bin/activate`, Windows:
`.venv\Scripts\activate`), then `pip install -r requirements-dev.txt`.

- Open the PR on GitHub. Any teammate can review it.
- Merge with **"Create a merge commit"**.
- Test files must be named `test_something.py`. Otherwise pytest skips them without telling you.
- For parts 8 and 11, don't copy the whole page or `ui.py` at once: they use code that may not be on
  `main` yet. Copy only what you need.
- Never commit the Excel file, birth dates, or a child's posyandu.

## What we decided

- **Data:** we use 27,638 children, not all 40,071. The 2021-2023 rows and the 2024 `M`/`F` rows
  contain only stunted children, and most `M`/`F` rows are repeats. Excel had also turned about
  20,000 weights into dates, which we repaired.
- **Privacy:** `children.csv` has no names, birth dates or posyandu. The priority list stays in the
  browser and is never saved on the server.
- **Status:** a HAZ of exactly -2 is normal. Stunted means *below* -2.
- **KNN doesn't use height,** because the label is calculated from height (data leakage).
- **KNN warns at 2 of 7 votes,** because missing a child is worse than a false alarm. It finds 62% of
  stunted children, but about 6 in 10 warnings are wrong.
- **K-means:** the risk answers are simulated, because the dataset has none. A stunted child is
  always "urgent".
- **We write the algorithms ourselves.** Libraries only check our results.

## Before the demo

- [ ] Write the report. Explain the real split of work, because it differs from the proposal.
- [ ] State our limits: a screening aid, not a diagnosis; the risk numbers aren't from Jeneponto;
      early-warning recall couldn't be measured with this dataset.
- [ ] Explain your own part to the other two, without notes.
- [ ] Practise the full demo at least twice.

