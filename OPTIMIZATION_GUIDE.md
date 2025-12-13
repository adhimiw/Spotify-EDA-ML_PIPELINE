# Spotify EDA-ML Pipeline: Optimization Guide

## Current Status Analysis

Your project has a solid foundation with:
- **2 Jupyter notebooks** for EDA and MySQL loading
- **8,582 tracks** from **2,548 artists** across multiple genres
- **Clear roadmap** in plan.md (4-week build)
- **Normalized MySQL schema** with proper relationships

## Top Optimization Opportunities

### 1. Data Loading & EDA Optimization

#### Problem
Current approach reads full CSVs into memory without optimization:
```python
df = pd.read_csv('../spotify_data clean.csv')
```

#### Optimization Strategy
**Specify dtypes and columns early:**
```python
dtype_dict = {
    'track_id': 'object',
    'track_name': 'object',
    'track_popularity': 'int16',
    'explicit': 'bool',
    'artist_followers': 'int32',
    'album_release_date': 'object'
}

df = pd.read_csv(
    'spotify_data clean.csv',
    dtype=dtype_dict,
    usecols=['track_id', 'track_name', 'track_popularity', 'explicit', 
             'artist_name', 'artist_followers', 'album_release_date'],
    low_memory=False
)
```

**Benefits:**
- 40-60% memory reduction
- 20-30% faster loading
- Only load columns you need

#### Cache Intermediate Results
```python
# After cleaning, save as Parquet
df.to_parquet('data/spotify_processed.parquet', index=False)

# Next time, load from Parquet (3-5x faster than CSV)
df = pd.read_parquet('data/spotify_processed.parquet')
```

#### Vectorize Operations
Instead of:
```python
def categorize_popularity(pop):
    if pop < 30: return 'low'
    elif pop < 70: return 'medium'
    else: return 'high'

df['popularity_category'] = df['track_popularity'].apply(categorize_popularity)
```

Use:
```python
df['popularity_category'] = pd.cut(
    df['track_popularity'],
    bins=[0, 30, 70, 100],
    labels=['low', 'medium', 'high'],
    include_lowest=True
)
```

**Speedup:** 50-100x faster on 8,500+ rows

### 2. Feature Engineering & Preprocessing

#### Create a Feature Engineering Pipeline
```python
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline

preprocessor = ColumnTransformer(
    transformers=[
        ('num', StandardScaler(), 
         ['artist_followers', 'track_duration_min', 'track_number']),
        ('cat', OneHotEncoder(max_categories=20, sparse_output=False), 
         ['album_type', 'genre'])
    ]
)

# Use in ML pipeline
ml_pipeline = Pipeline([
    ('preprocessor', preprocessor),
    ('model', RandomForestRegressor(n_estimators=100, max_depth=10))
])

# All preprocessing + model training in one go
ml_pipeline.fit(X_train, y_train)
```

**Benefits:**
- Single pass through data
- Prevents data leakage
- Easy cross-validation
- Reproducible

#### Feature Selection
For your dataset, drop low-variance features:
```python
from sklearn.feature_selection import VarianceThreshold

# Remove features with <5% variance
selector = VarianceThreshold(threshold=0.05)
X_selected = selector.fit_transform(X)
```

### 3. Model Training Optimization

#### Use RandomizedSearchCV for Hyperparameter Tuning
Instead of exhaustive GridSearchCV (expensive on multiple models):

```python
from sklearn.model_selection import RandomizedSearchCV

param_dist = {
    'model__n_estimators': [50, 100, 200],
    'model__max_depth': [5, 10, 15, None],
    'model__min_samples_split': [2, 5, 10]
}

search = RandomizedSearchCV(
    ml_pipeline,
    param_dist,
    n_iter=20,  # Test 20 random combinations
    cv=5,
    n_jobs=-1,  # Use all CPU cores
    scoring='r2'
)

search.fit(X_train, y_train)
print(f"Best R² Score: {search.best_score_:.4f}")
print(f"Best Parameters: {search.best_params_}")
```

**Speedup:** 5-10x faster than GridSearchCV with multiple models

#### Parallelize Model Training
```python
from sklearn.ensemble import RandomForestRegressor
import joblib

# Use all cores
rf_model = RandomForestRegressor(
    n_estimators=100,
    max_depth=10,
    n_jobs=-1  # Parallel training
)

rf_model.fit(X_train, y_train)

# Save model efficiently
joblib.dump(rf_model, 'models/rf_model.pkl', compress=3)
```

### 4. Project Structure for Scalability

#### Recommended Modular Structure
```
spotify-analytics/
├── src/
│   ├── __init__.py
│   ├── data.py          # Data loading & preprocessing
│   ├── features.py      # Feature engineering
│   ├── models.py        # ML model definitions
│   └── evaluation.py    # Metrics & validation
├── notebooks/
│   ├── 01_eda.ipynb
│   ├── 02_preprocessing.ipynb
│   └── 03_modeling.ipynb
├── config.yaml          # Configuration (paths, hyperparams)
├── requirements.txt
└── README.md
```

#### Example: src/data.py
```python
import pandas as pd
from typing import Tuple

class DataLoader:
    def __init__(self, csv_path: str, dtype_dict: dict = None):
        self.csv_path = csv_path
        self.dtype_dict = dtype_dict
    
    def load(self) -> pd.DataFrame:
        """Load CSV with optimization."""
        return pd.read_csv(
            self.csv_path,
            dtype=self.dtype_dict,
            low_memory=False
        )
    
    def clean_genres(self, df: pd.DataFrame) -> pd.DataFrame:
        """Parse genre strings into list."""
        df['genres'] = df['artist_genres'].str.strip("[]").str.split("', '")
        return df
    
    def create_year_feature(self, df: pd.DataFrame) -> pd.DataFrame:
        """Extract year from album_release_date."""
        df['release_year'] = pd.to_datetime(
            df['album_release_date'], 
            errors='coerce'
        ).dt.year
        return df

loader = DataLoader('spotify_data clean.csv', dtype_dict={
    'track_popularity': 'int16',
    'artist_followers': 'int32'
})

df = loader.load()
df = loader.clean_genres(df)
df = loader.create_year_feature(df)
```

#### Example: src/features.py
```python
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer

def get_preprocessing_pipeline():
    """Create reusable preprocessing pipeline."""
    return ColumnTransformer(
        transformers=[
            ('num', StandardScaler(), 
             ['artist_followers', 'track_duration_min']),
            ('cat', OneHotEncoder(max_categories=20),
             ['album_type'])
        ]
    )

def engineer_features(df):
    """Create derived features."""
    df['career_length'] = df['release_year'].max() - df['release_year']
    df['log_followers'] = np.log1p(df['artist_followers'])
    df['explicit_ratio'] = df.groupby('artist_id')['explicit'].transform('mean')
    return df
```

#### Example: config.yaml
```yaml
data:
  raw_path: 'data/spotify_data clean.csv'
  processed_path: 'data/spotify_processed.parquet'
  
features:
  numeric: ['artist_followers', 'track_duration_min', 'track_number']
  categorical: ['album_type', 'genre']
  
model:
  type: 'random_forest'
  params:
    n_estimators: 100
    max_depth: 10
    n_jobs: -1
  
cv_folds: 5
test_size: 0.2
random_state: 42
```

### 5. Database Query Optimization

#### Add Indexes for Common Queries
```sql
-- Already in your plan, but critical for performance
CREATE INDEX idx_artist_popularity ON artists(artist_popularity);
CREATE INDEX idx_track_popularity ON tracks(track_popularity);
CREATE INDEX idx_release_year ON albums(release_year);
CREATE INDEX idx_artist_id ON tracks(artist_id);
```

#### Vectorize MySQL Inserts
Instead of row-by-row:
```python
# DON'T DO THIS - slow
for idx, row in df.iterrows():
    cursor.execute("INSERT INTO tracks VALUES (...)", row)
```

Use pandas to_sql:
```python
# Much faster - vectorized
df.to_sql('tracks', conn, if_exists='append', index=False, chunksize=1000)
```

### 6. Logging & Experiment Tracking

#### Simple CSV Logging
```python
import csv
from datetime import datetime

class ExperimentLogger:
    def __init__(self, log_file='experiments.csv'):
        self.log_file = log_file
    
    def log(self, model_name, r2_score, mae, config):
        with open(self.log_file, 'a', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=[
                'timestamp', 'model', 'r2', 'mae', 'config'
            ])
            writer.writerow({
                'timestamp': datetime.now().isoformat(),
                'model': model_name,
                'r2': r2_score,
                'mae': mae,
                'config': config
            })

logger = ExperimentLogger()
logger.log('RandomForest_v1', 0.75, 12.5, '{n_est:100}')
```

## Quick Wins (Start Here)

1. **Replace CSV with Parquet** (5 min, saves 60% memory)
   ```python
   df.to_parquet('data/spotify_processed.parquet')
   df = pd.read_parquet('data/spotify_processed.parquet')  # 5x faster
   ```

2. **Add dtype optimization to notebook 01** (10 min, saves 40% loading time)
   ```python
   dtype_dict = {'track_popularity': 'int16', 'artist_followers': 'int32'}
   df = pd.read_csv(..., dtype=dtype_dict)
   ```

3. **Use RandomizedSearchCV instead of GridSearchCV** (20 min, saves hours of tuning)
   ```python
   RandomizedSearchCV(pipeline, param_dist, n_iter=20, n_jobs=-1)
   ```

4. **Create src/ folder with modular scripts** (1 hour, enables collaboration & testing)
   - src/data.py
   - src/features.py
   - src/models.py

## Performance Benchmarks (Estimated)

| Optimization | Speed Improvement | Memory Reduction |
|---|---|---|
| CSV → Parquet | 5x faster | 60% less |
| Dtype optimization | 1.4x faster | 40% less |
| Vectorized operations | 50-100x faster | - |
| Pipeline preprocessing | 2x faster | Lower peak memory |
| Parallel model training | 8x faster (8 cores) | - |
| Feature selection | 2x faster inference | - |

## Next Actions

1. **Week 1**: Implement data loading & Parquet caching
2. **Week 2**: Create modular src/ structure
3. **Week 3**: Add feature engineering pipeline
4. **Week 4**: Implement hyperparameter tuning with RandomizedSearch

Start with the quick wins - they're high-impact, low-effort changes!
