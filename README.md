# Spotify EDA + MySQL Loader (Notebooks)

This repo contains two Jupyter notebooks that take a Spotify tracks dataset, perform exploratory data analysis (EDA), generate a cleaned/feature-enhanced dataset, and (optionally) load it into a MySQL database.

## Notebooks

- [notebooks/01_data_exploration.ipynb](notebooks/01_data_exploration.ipynb)
  - Loads the raw CSV(s)
  - Performs EDA (distributions, top artists, genres, time trends, explicit analysis, correlations)
  - Creates derived fields: `popularity_bucket`, `release_year`, `explicit_bool`
  - Saves output to [data/spotify_processed.csv](data/spotify_processed.csv)

- [notebooks/02_mysql_database_design.ipynb](notebooks/02_mysql_database_design.ipynb)
  - Creates the MySQL database + tables (`artists`, `albums`, `tracks`)
  - Loads data from [data/spotify_processed.csv](data/spotify_processed.csv)
  - Runs a few validation queries

## Data Files

Expected files (already in this workspace):
- [spotify_data clean.csv](spotify_data%20clean.csv)
- [track_data_final.csv](track_data_final.csv)
- Generated output: [data/spotify_processed.csv](data/spotify_processed.csv)

## Requirements

- Python 3.9+ (3.10/3.11 recommended)
- Jupyter (VS Code notebooks or JupyterLab)
- Optional: MySQL 8.0+ (only needed for Notebook 02)

Install Python packages:

```bash
pip install -r requirements.txt
```

## Run: Notebook 01 (EDA)

Open and run [notebooks/01_data_exploration.ipynb](notebooks/01_data_exploration.ipynb) top-to-bottom.

Outputs:
- Writes [data/spotify_processed.csv](data/spotify_processed.csv)
- Shows multiple plots (matplotlib/seaborn)

Notes:
- The notebook reads files using relative paths like `../spotify_data clean.csv`. Run the notebook with the working directory set to the `notebooks/` folder (VS Code does this by default when opening the notebook from that folder).

## Run: Notebook 02 (MySQL schema + load)

1) Ensure MySQL is running and you can connect.

2) Set environment variables (PowerShell):

```powershell
$env:SPOTIFY_DB_HOST = "localhost"
$env:SPOTIFY_DB_USER = "root"
$env:SPOTIFY_DB_PASSWORD = "your_password"
$env:SPOTIFY_DB_NAME = "spotify_analytics"
```

3) Open and run [notebooks/02_mysql_database_design.ipynb](notebooks/02_mysql_database_design.ipynb).

It will:
- Create database `spotify_analytics` if missing
- Create tables (`artists`, `albums`, `tracks`)
- Insert records from `data/spotify_processed.csv`

## Troubleshooting

- **File not found (CSV paths)**: Confirm you opened the notebook from `notebooks/` and the CSVs exist at the repo root.
- **MySQL connection errors**: Verify host/user/password, and that your MySQL server allows local connections.
- **Plots not showing**: In VS Code, ensure you’re running in a Python environment with `matplotlib` installed.

## Project Scope

This README documents the notebooks that exist in this repo today. The larger roadmap (ML models, Power BI dashboards, extra notebooks) is described in [plan.md](plan.md) but not fully implemented here.
