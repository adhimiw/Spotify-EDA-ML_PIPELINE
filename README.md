# Spotify Analytics & Machine Learning

**How much can release metadata tell us about track popularity for artists the model has never seen?**

Across 8,582 tracks, album tracks averaged **9.30 points more** than singles. On a separate test of 2,017 tracks by unseen artists, gradient boosting reduced mean absolute error by **11.0%** compared with predicting the training average. Individual predictions still missed by nearly 17 points on average.

[Explore the charts](notebooks/01_data_exploration.ipynb) · [Review the SQL and model checks](Interview_SQL.ipynb) · [Inspect the metrics](validated/metrics.json)

![Mean popularity by release format and mean absolute prediction error on unseen artists](validated/summary.png)

## Problem statement

A music analyst comparing release strategies faces two different questions. Do songs on albums, singles and compilations have different popularity scores in this catalog? And can metadata available at release estimate the popularity of a track by an unfamiliar artist?

The first question calls for a descriptive analysis. The second requires a test that prevents the model from seeing the same artist or album during training. The target is the recorded Spotify track popularity score on a 0–100 scale. The dataset contains a snapshot, so these results cannot establish how a new release will perform after a specific number of days.

## Workflow

```mermaid
flowchart TD
    A[Spotify CSV extracts] --> B[Explore distributions and prepare track data]
    B --> C[8,582 unique track IDs]
    C --> D[Join tracks to albums in SQL]
    D --> E[Compare popularity by release format]
    C --> F[Exclude 3 rows missing artist names]
    F --> G[Group linked artists and albums]
    G --> H[6,562 training tracks]
    G --> I[2,017 held-out tracks]
    H --> J[Five-fold grouped cross-validation]
    J --> K[Refit selected gradient boosting model]
    H --> L[Training mean baseline]
    K --> M[Evaluate both methods on the holdout]
    L --> M
    I --> M
    M --> N[Metrics and reproducible chart]
    E --> N
```

## Data and approach

The [processed extract](data/spotify_processed.csv) is the common input for the SQL and modeling steps. It contains 18 fields and 5,205 distinct albums. The two source CSVs are available as [spotify_data clean.csv](spotify_data%20clean.csv) and [track_data_final.csv](track_data_final.csv). All reported results use the repository extract.

### 1. Explore and compare release formats

The [EDA notebook](notebooks/01_data_exploration.ipynb) examines popularity distributions, artists, genres, explicit content, release dates and correlations. The [SQL analysis](release_analysis.py) joins tracks to albums using `album_id`. Each track contributes once to the average, so an album with more sampled tracks contributes more observations.

| Release format | Tracks | Distinct albums | Mean popularity |
| --- | ---: | ---: | ---: |
| Album | 5,856 | 2,756 | 55.66 |
| Single | 2,219 | 2,154 | 46.36 |
| Compilation | 507 | 295 | 40.51 |

The gap is descriptive. Artist reach, catalog selection and release year could all affect the averages. A release strategy decision would require comparisons within similar artists and time periods.

### 2. Prevent target leakage

An earlier experiment calculated artist-level popularity statistics before splitting the data. A held-out track could influence its own predictors. Those historical scores are excluded from this evaluation.

- **Features.** Duration, track number, album size, explicit flag, release year, month, weekday and release format. The model excludes artist popularity, follower counts, track identifiers, popularity buckets and all target aggregates.
- **Groups.** The pipeline connects normalized artist names to album IDs. A compilation can connect several artists, so every connected component stays on one side of the split.
- **Holdout.** The split reserves 20% of groups with seed 42. Group sizes vary, leaving 2,017 tracks across 505 artist names and 1,125 albums for testing. No track ID, album ID or normalized artist name overlaps training.
- **Selection.** Five-fold grouped cross-validation compares four combinations of tree size and iteration count. The pipeline fits release-format encoding inside each fold and selects the lowest mean absolute error. It then refits on all 6,562 training rows.

### 3. Evaluate on unseen artists

| Method | MAE ↓ | RMSE ↓ | R² ↑ |
| --- | ---: | ---: | ---: |
| Training mean | 18.81 | 23.04 | −0.004 |
| Histogram gradient boosting | **16.75** | **21.45** | **0.130** |

The selected model uses 120 iterations and up to 7 leaves per tree. Its mean cross-validation MAE was 18.00 points. On the holdout it saved about 2.06 points of absolute error per track versus the baseline. The low R² indicates that much of the variation remains unexplained.

## Run locally

Use Python 3.12. The default workflow runs from the checked-in CSV with in-memory SQLite. MySQL is optional.

```bash
git clone https://github.com/adhimiw/Spotify-EDA-ML_PIPELINE.git
cd Spotify-EDA-ML_PIPELINE
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest -v
python release_analysis.py
python validate_popularity.py
python build_report.py
jupyter lab Interview_SQL.ipynb
```

On Windows PowerShell, activate the environment with `.venv\Scripts\Activate.ps1`. Run the commands from the repository root. The [validation notebook](Interview_SQL.ipynb) can also train the model if local artifacts are missing.

| Output | Purpose |
| --- | --- |
| [validated/metrics.json](validated/metrics.json) | Split counts, feature list, model settings and evaluation scores |
| [validated/summary.png](validated/summary.png) | Comparison chart generated by [build_report.py](build_report.py) |
| `validated/holdout.csv` | Local track IDs, observations and predictions |
| `validated/release_metadata.joblib` | Locally trained pipeline for checking predictions |

Training replaces the generated outputs. Only load model files you trained or trust. The [tests](test_popularity.py) check that related artists stay together, target-derived fields are unnecessary and the SQL join preserves track and album counts.

## Optional MySQL workflow

The [schema](sql/schema.sql) models artists, albums and tracks. For an existing populated database, set `SPOTIFY_DB_HOST`, `SPOTIFY_DB_PORT`, `SPOTIFY_DB_NAME`, `SPOTIFY_DB_USER` and `SPOTIFY_DB_PASSWORD` in your environment. Use a read-only account. The analysis defaults to host `127.0.0.1`, port `3306` and database `spotify_analytics`. Setting the user enables MySQL. Run `python release_analysis.py` to execute the same query.

> **Data safety** — The original [database setup notebook](notebooks/02_mysql_database_design.ipynb) and schema contain `DROP TABLE` statements. Use them only on a disposable MySQL instance. The EDA notebook writes the processed CSV when rerun. Use a separate checkout if you need to preserve a local extract.

## Limitations and next steps

Artist names are imperfect identifiers. Aliases and shared names can distort grouping. The catalog also has uneven coverage across artists and years. A stronger follow-up would use stable artist IDs, collect popularity at a fixed interval after release and evaluate on later releases. That would answer the forecasting question directly.
