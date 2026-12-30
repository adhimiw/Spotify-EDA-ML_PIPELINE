"""Summarize the public extract locally or use a read-only MySQL query."""

import os
import sqlite3
from pathlib import Path

import pandas as pd

QUERY = """
SELECT a.album_type AS release_format, COUNT(*) AS tracks,
       COUNT(DISTINCT a.album_id) AS albums,
       ROUND(AVG(t.track_popularity), 2) AS mean_popularity
FROM tracks AS t JOIN albums AS a USING (album_id)
GROUP BY a.album_type ORDER BY tracks DESC
"""


def release_summary():
    if os.getenv("SPOTIFY_DB_USER"):
        import mysql.connector

        with (
            mysql.connector.connect(
                host=os.getenv("SPOTIFY_DB_HOST", "127.0.0.1"),
                port=int(os.getenv("SPOTIFY_DB_PORT", "3306")),
                user=os.environ["SPOTIFY_DB_USER"],
                password=os.environ["SPOTIFY_DB_PASSWORD"],
                database=os.getenv("SPOTIFY_DB_NAME", "spotify_analytics"),
            ) as connection,
            connection.cursor(dictionary=True) as cursor,
        ):
            cursor.execute(QUERY)
            return pd.DataFrame(cursor.fetchall())
    data = pd.read_csv(
        Path(__file__).parent / "data/spotify_processed.csv", keep_default_na=False
    )
    albums = data[["album_id", "album_type"]].drop_duplicates()
    if not albums.album_id.is_unique:
        raise ValueError("Conflicting release formats for an album")
    connection = sqlite3.connect(":memory:")
    try:
        albums.to_sql("albums", connection, index=False)
        data[["track_id", "album_id", "track_popularity"]].to_sql(
            "tracks", connection, index=False
        )
        return pd.read_sql_query(QUERY, connection)
    finally:
        connection.close()


if __name__ == "__main__":
    print(release_summary().to_string(index=False))
