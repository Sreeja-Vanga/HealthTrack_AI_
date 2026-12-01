-- HealthTrack AI MySQL schema (fresh installs; includes migration 001). Existing DBs: python database/migrate.py
--   Run:  mysql -u root -p < backend/database/schema.sql
CREATE DATABASE IF NOT EXISTS healthtrack CHARACTER SET utf8mb4;
USE healthtrack;

CREATE TABLE IF NOT EXISTS users (
  user_id INT AUTO_INCREMENT PRIMARY KEY,
  full_name VARCHAR(120) NOT NULL,
  email VARCHAR(255) NOT NULL UNIQUE,
  password_hash VARCHAR(255) NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS symptoms (
  symptom_id INT AUTO_INCREMENT PRIMARY KEY,
  symptom_name VARCHAR(80) NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS predictions (
  prediction_id INT AUTO_INCREMENT PRIMARY KEY,
  user_id INT NOT NULL,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  input_text TEXT NULL,
  route VARCHAR(20) NOT NULL DEFAULT 'xgboost_only',
  emergency_level VARCHAR(12) NOT NULL DEFAULT 'none',
  analysis_json LONGTEXT NULL,
  INDEX idx_predictions_user (user_id, created_at),
  FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS prediction_symptoms (
  id INT AUTO_INCREMENT PRIMARY KEY,
  prediction_id INT NOT NULL,
  symptom_id INT NOT NULL,
  FOREIGN KEY (prediction_id) REFERENCES predictions(prediction_id) ON DELETE CASCADE,
  FOREIGN KEY (symptom_id) REFERENCES symptoms(symptom_id)
);
CREATE TABLE IF NOT EXISTS prediction_results (
  result_id INT AUTO_INCREMENT PRIMARY KEY,
  prediction_id INT NOT NULL,
  condition_name VARCHAR(120) NOT NULL,
  model_score DECIMAL(5,1) NOT NULL,
  `rank` INT NOT NULL,
  FOREIGN KEY (prediction_id) REFERENCES predictions(prediction_id) ON DELETE CASCADE
);
