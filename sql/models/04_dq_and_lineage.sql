-- Lineage + data-quality bookkeeping: every report figure traces to a run.
CREATE TABLE pipeline_runs (
  run_id TEXT PRIMARY KEY, started_at TEXT, finished_at TEXT,
  seed INTEGER, scale TEXT, status TEXT, counts_json TEXT);
CREATE TABLE lineage_events (
  run_id TEXT, stage TEXT, source_table TEXT, target_table TEXT,
  rows_in INTEGER, rows_out INTEGER, detail TEXT, recorded_at TEXT);
CREATE TABLE dq_results (
  run_id TEXT, check_name TEXT, table_name TEXT, status TEXT,
  observed REAL, threshold REAL, detail TEXT);
CREATE TABLE quarantine (
  run_id TEXT, source TEXT, record_id TEXT, reason TEXT, payload_json TEXT);
