"""Estimate snapshot popularity for unseen artists from release metadata."""

import json
from pathlib import Path

import joblib
import networkx as nx
import pandas as pd
from sklearn.compose import make_column_transformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import GridSearchCV, GroupKFold, GroupShuffleSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "validated"
NUMERIC = [
    "track_duration_min",
    "track_number",
    "album_total_tracks",
    "explicit",
    "release_year",
    "release_month",
    "release_weekday",
]
FEATURES = NUMERIC + ["album_type"]


def prepare(d):
    """Allow only metadata available at release, regardless of extra input columns."""
    date = pd.to_datetime(d.album_release_date, format="%Y-%m-%d")
    return d.assign(
        release_year=date.dt.year,
        release_month=date.dt.month,
        release_weekday=date.dt.day_of_week,
    )[FEATURES]


def groups(d):
    # A compilation may link multiple artists. Keep the entire component together.
    artist = "artist:" + d.artist_name.str.strip().str.casefold()
    album = "album:" + d.album_id
    graph = nx.Graph()
    graph.add_edges_from(zip(artist, album))
    components = {
        node: i for i, g in enumerate(nx.connected_components(graph)) for node in g
    }
    return artist.map(components)


def evaluate(y, pred):
    return {
        "R2": r2_score(y, pred),
        "MAE": mean_absolute_error(y, pred),
        "RMSE": root_mean_squared_error(y, pred),
    }


def run():
    d = pd.read_csv(ROOT / "data/spotify_processed.csv", keep_default_na=False)
    d = d.loc[d.artist_name.str.strip().ne("")].reset_index(drop=True)
    if not d.track_id.is_unique or not d.track_popularity.between(0, 100).all():
        raise ValueError("Expected unique track IDs and popularity between 0 and 100")
    if d[["album_id", "track_id"]].eq("").any().any():
        raise ValueError("Missing album or track ID")
    X, y, g = prepare(d), d.track_popularity, groups(d)
    tr, te = next(
        GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42).split(X, groups=g)
    )
    if not set(g.iloc[tr]).isdisjoint(g.iloc[te]):
        raise ValueError("Artist or album group appears on both sides of the split")
    pd.testing.assert_frame_equal(
        X, prepare(d.assign(track_popularity=-1, popularity_bucket="hidden"))
    )
    pipe = make_pipeline(
        make_column_transformer(
            (
                OneHotEncoder(handle_unknown="ignore", sparse_output=False),
                ["album_type"],
            ),
            ("passthrough", NUMERIC),
        ),
        HistGradientBoostingRegressor(
            random_state=42, early_stopping=False, learning_rate=0.06
        ),
    )
    search = GridSearchCV(
        pipe,
        {
            "histgradientboostingregressor__max_leaf_nodes": [7, 15],
            "histgradientboostingregressor__max_iter": [60, 120],
        },
        cv=GroupKFold(5),
        scoring="neg_mean_absolute_error",
        refit=True,
    )
    search.fit(X.iloc[tr], y.iloc[tr], groups=g.iloc[tr])
    base = DummyRegressor(strategy="mean").fit(X.iloc[tr], y.iloc[tr])
    pred = search.predict(X.iloc[te])
    scores = {
        "train": len(tr),
        "test": len(te),
        "test_artists": d.artist_name.iloc[te].nunique(),
        "test_albums": d.album_id.iloc[te].nunique(),
        "features": FEATURES,
        "cv_mae": -search.best_score_,
        "parameters": search.best_params_,
        "model": evaluate(y.iloc[te], pred),
        "baseline": evaluate(y.iloc[te], base.predict(X.iloc[te])),
    }
    OUTPUT.mkdir(exist_ok=True)
    joblib.dump(search.best_estimator_, OUTPUT / "release_metadata.joblib")
    d.iloc[te][["track_id", "track_popularity"]].assign(predicted=pred).to_csv(
        OUTPUT / "holdout.csv", index=False
    )
    (OUTPUT / "metrics.json").write_text(json.dumps(scores, indent=2))
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    run()
