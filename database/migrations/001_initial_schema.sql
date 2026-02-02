-- Trading Bot Initial Schema Migration
-- Version: 1.0.0
-- Created: 2024-10-01
-- Purpose: Create base tables for trading bot operations

-- Enable foreign keys
PRAGMA foreign_keys = ON;

-- Signals table - stores all generated trading signals
CREATE TABLE IF NOT EXISTS signals (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset TEXT NOT NULL,
    signal_type TEXT NOT NULL CHECK (signal_type IN ('BUY', 'SELL', 'HOLD')),
    confidence REAL NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    indicators_json TEXT NOT NULL,
    recommendation TEXT,
    timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Create indices for common queries
CREATE INDEX idx_signals_asset ON signals(asset);
CREATE INDEX idx_signals_timestamp ON signals(timestamp);
CREATE INDEX idx_signals_signal_type ON signals(signal_type);
CREATE INDEX idx_signals_confidence ON signals(confidence);

-- Signal performance tracking table
CREATE TABLE IF NOT EXISTS signal_performance (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    signal_id INTEGER NOT NULL,
    actual_return REAL,
    predicted_return REAL,
    accuracy_score REAL,
    evaluation_timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (signal_id) REFERENCES signals(id) ON DELETE CASCADE
);

CREATE INDEX idx_signal_performance_signal_id ON signal_performance(signal_id);
CREATE INDEX idx_signal_performance_timestamp ON signal_performance(evaluation_timestamp);

-- Technical indicators cache table
CREATE TABLE IF NOT EXISTS indicators_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset TEXT NOT NULL,
    indicator_name TEXT NOT NULL,
    indicator_value REAL NOT NULL,
    period TEXT NOT NULL,
    timestamp DATETIME NOT NULL,
    expires_at DATETIME NOT NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE UNIQUE INDEX idx_indicators_cache_unique ON indicators_cache(asset, indicator_name, period, timestamp);
CREATE INDEX idx_indicators_cache_expires ON indicators_cache(expires_at);

-- Configuration audit log
CREATE TABLE IF NOT EXISTS config_audit_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    config_key TEXT NOT NULL,
    old_value TEXT,
    new_value TEXT NOT NULL,
    changed_by TEXT,
    change_reason TEXT,
    timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_config_audit_log_timestamp ON config_audit_log(timestamp);
CREATE INDEX idx_config_audit_log_key ON config_audit_log(config_key);

-- System health metrics table
CREATE TABLE IF NOT EXISTS system_health (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    metric_name TEXT NOT NULL,
    metric_value REAL NOT NULL,
    metric_unit TEXT,
    timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_system_health_metric ON system_health(metric_name);
CREATE INDEX idx_system_health_timestamp ON system_health(timestamp);

-- Error logs table
CREATE TABLE IF NOT EXISTS error_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    module TEXT NOT NULL,
    error_message TEXT NOT NULL,
    error_type TEXT NOT NULL,
    stack_trace TEXT,
    context_data TEXT,
    severity TEXT NOT NULL CHECK (severity IN ('INFO', 'WARNING', 'ERROR', 'CRITICAL')),
    timestamp DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolved_at DATETIME
);

CREATE INDEX idx_error_logs_module ON error_logs(module);
CREATE INDEX idx_error_logs_severity ON error_logs(severity);
CREATE INDEX idx_error_logs_timestamp ON error_logs(timestamp);

-- Create trigger to auto-update timestamps
CREATE TRIGGER update_signals_timestamp 
AFTER UPDATE ON signals 
FOR EACH ROW 
BEGIN 
    UPDATE signals SET updated_at = CURRENT_TIMESTAMP WHERE id = NEW.id; 
END;

-- Statistics view for quick access
CREATE VIEW IF NOT EXISTS signals_statistics AS
SELECT 
    asset,
    signal_type,
    COUNT(*) as total_signals,
    AVG(confidence) as avg_confidence,
    MIN(confidence) as min_confidence,
    MAX(confidence) as max_confidence,
    MAX(timestamp) as latest_signal
FROM signals
GROUP BY asset, signal_type;

-- Migration tracking table
CREATE TABLE IF NOT EXISTS migrations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    version TEXT NOT NULL UNIQUE,
    description TEXT NOT NULL,
    executed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    execution_time_ms INTEGER,
    status TEXT NOT NULL CHECK (status IN ('SUCCESS', 'FAILED', 'ROLLED_BACK'))
);

-- Record this migration
INSERT INTO migrations (version, description, status) 
VALUES ('001_initial_schema', 'Create initial database schema', 'SUCCESS');