import unittest
from unittest.mock import patch

import pandas as pd

from release_analysis import release_summary
from validate_popularity import ROOT, groups, prepare


class PopularityTests(unittest.TestCase):
    def test_transitive_album_groups(self):
        sample = pd.DataFrame(
            {
                "artist_name": ["A", " a ", "B", "B", "C"],
                "album_id": ["1", "2", "2", "3", "4"],
            }
        )
        labels = groups(sample)
        self.assertEqual(labels.iloc[:4].nunique(), 1)
        self.assertNotEqual(labels.iloc[0], labels.iloc[4])

    def test_features_do_not_depend_on_popularity(self):
        data = pd.read_csv(ROOT / "data/spotify_processed.csv", keep_default_na=False)
        features = prepare(data)
        stripped = data.drop(
            columns=[
                "track_popularity",
                "popularity_bucket",
                "artist_name",
                "artist_followers",
                "artist_popularity",
                "track_id",
                "album_id",
            ]
        )
        pd.testing.assert_frame_equal(features, prepare(stripped))

    @patch.dict("os.environ", {"SPOTIFY_DB_USER": ""})
    def test_album_join_preserves_rows(self):
        result = release_summary()
        self.assertEqual(result.tracks.sum(), 8582)
        self.assertEqual(result.albums.sum(), 5205)


if __name__ == "__main__":
    unittest.main()
