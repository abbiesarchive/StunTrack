# StunTrack

An Intelligent Agent for Early Stunting Risk Screening and Posyandu Finding, for toddlers
(0–59 months) in Jeneponto, South Sulawesi. University AI project. It is a screening aid, **not a diagnosis**.

## Run it

Needs Python 3.11 or 3.12.

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
streamlit run app.py
pytest                             # run all tests
```

## How it works

| Part | Question it answers | Code |
|---|---|---|
| WHO z-score + logic rules | Is the child stunted now? | `core/zscore.py`, `core/rules.py` |
| Bayesian network | How high is the risk, and why? | `core/bayes_net.py` |
| KNN (without height) | What do similar children look like? | `core/knn_model.py` |
| K-means | Who should cadres visit first? | `core/kmeans.py` |
| A* search | What is the shortest route to help? | `core/astar.py`, `core/road_graph.py` |

We wrote the algorithms ourselves. scikit-learn, pgmpy and networkx only check them in the tests.

## Rebuild the data and models

Only needed after a change. Put `Overall data.xlsx` in `data/raw/` first.

```bash
python scripts/prepare_data.py
python scripts/build_graph.py      # downloads the roads from OpenStreetMap
python scripts/train_knn.py
python scripts/train_kmeans.py
python scripts/evaluate.py
```

Results: [docs/evaluation.md](docs/evaluation.md). Sources: [docs/cpt_sources.md](docs/cpt_sources.md).

Data: Husna RS et al. (2025), Mendeley Data, CC BY 4.0, https://doi.org/10.17632/wzwpc9j5bx.1.
Roads: © OpenStreetMap contributors.
