
-- Spotify Analytics Database Schema
-- Generated: 2025-12-11 22:04:26.413796

CREATE DATABASE IF NOT EXISTS spotify_analytics;
USE spotify_analytics;

-- Drop existing tables

DROP TABLE IF EXISTS tracks;
DROP TABLE IF EXISTS albums;
DROP TABLE IF EXISTS artists;


-- Create Artists Table

CREATE TABLE IF NOT EXISTS artists (
    artist_id INT AUTO_INCREMENT PRIMARY KEY,
    artist_name VARCHAR(255) NOT NULL,
    artist_popularity INT DEFAULT 0,
    artist_followers BIGINT DEFAULT 0,
    artist_genres TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    UNIQUE KEY unique_artist_name (artist_name(191))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- Create Albums Table

CREATE TABLE IF NOT EXISTS albums (
    album_id VARCHAR(50) PRIMARY KEY,
    album_name VARCHAR(255) NOT NULL,
    album_release_date DATE,
    album_total_tracks INT DEFAULT 0,
    album_type ENUM('album', 'single', 'compilation') DEFAULT 'album',
    artist_id INT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (artist_id) REFERENCES artists(artist_id) ON DELETE SET NULL,
    INDEX idx_album_release (album_release_date),
    INDEX idx_album_type (album_type)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;


-- Create Tracks Table

CREATE TABLE IF NOT EXISTS tracks (
    track_id VARCHAR(50) PRIMARY KEY,
    track_name VARCHAR(255) NOT NULL,
    track_number INT DEFAULT 1,
    track_popularity INT DEFAULT 0,
    track_duration_min DECIMAL(6,2) DEFAULT 0.00,
    explicit BOOLEAN DEFAULT FALSE,
    popularity_bucket VARCHAR(20),
    album_id VARCHAR(50),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    FOREIGN KEY (album_id) REFERENCES albums(album_id) ON DELETE SET NULL,
    INDEX idx_track_popularity (track_popularity),
    INDEX idx_explicit (explicit)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

