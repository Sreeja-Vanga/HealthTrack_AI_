-- Migration 001: hybrid XGBoost + RAG analysis. For EXISTING MySQL databases.
-- Non-destructive: existing rows are preserved (they default to route 'xgboost_only').
-- Preferred: `python database/migrate.py` (idempotent, also handles SQLite). Manual alternative below
-- (run once; MySQL errors with "Duplicate column name" if it was already applied).
USE healthtrack;
ALTER TABLE predictions ADD COLUMN input_text TEXT NULL;
ALTER TABLE predictions ADD COLUMN route VARCHAR(20) NOT NULL DEFAULT 'xgboost_only';
ALTER TABLE predictions ADD COLUMN emergency_level VARCHAR(12) NOT NULL DEFAULT 'none';
ALTER TABLE predictions ADD COLUMN analysis_json LONGTEXT NULL;
