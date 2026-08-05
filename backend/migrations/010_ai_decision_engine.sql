CREATE TABLE energy_budget (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    budget_date DATE NOT NULL,
    period VARCHAR(32) NOT NULL DEFAULT 'daily',
    budget_kwh DECIMAL(10,3) NOT NULL,
    used_kwh DECIMAL(10,3) NOT NULL DEFAULT 0,
    status VARCHAR(32) NOT NULL DEFAULT 'ok',
    source VARCHAR(64) NOT NULL DEFAULT 'mock',
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
        ON UPDATE CURRENT_TIMESTAMP(6),
    UNIQUE INDEX uq_energy_budget_date_period (budget_date, period),
    INDEX idx_energy_budget_status_date (status, budget_date)
);

CREATE TABLE energy_usage (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    device_id VARCHAR(64) NULL,
    usage_kwh DECIMAL(10,4) NOT NULL,
    estimated BOOLEAN NOT NULL DEFAULT TRUE,
    source VARCHAR(64) NOT NULL,
    measured_at DATETIME(6) NOT NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    CONSTRAINT fk_energy_usage_device
        FOREIGN KEY (device_id) REFERENCES devices(device_id),
    INDEX idx_energy_usage_device_time (device_id, measured_at),
    INDEX idx_energy_usage_time (measured_at)
);

CREATE TABLE energy_prediction (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    prediction_date DATE NOT NULL,
    predicted_kwh DECIMAL(10,3) NOT NULL,
    model VARCHAR(64) NOT NULL DEFAULT 'mock_estimator',
    input_json JSON NOT NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    INDEX idx_energy_prediction_date (prediction_date, created_at)
);

CREATE TABLE comfort_preferences (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    profile_key VARCHAR(64) NOT NULL,
    preferred_temperature DECIMAL(5,2) NOT NULL,
    preferred_humidity DECIMAL(5,2) NOT NULL,
    sleep_temperature DECIMAL(5,2) NOT NULL,
    away_temperature DECIMAL(5,2) NOT NULL,
    source VARCHAR(64) NOT NULL DEFAULT 'mock',
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
        ON UPDATE CURRENT_TIMESTAMP(6),
    UNIQUE INDEX uq_comfort_profile_key (profile_key)
);

CREATE TABLE schedule_cache (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    provider VARCHAR(64) NOT NULL,
    schedule_date DATE NOT NULL,
    payload_json JSON NOT NULL,
    fetched_at DATETIME(6) NOT NULL,
    expires_at DATETIME(6) NULL,
    INDEX idx_schedule_cache_date (schedule_date, fetched_at),
    INDEX idx_schedule_cache_expiry (expires_at)
);

CREATE TABLE weather_cache (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    provider VARCHAR(64) NOT NULL,
    payload_json JSON NOT NULL,
    observed_at DATETIME(6) NOT NULL,
    fetched_at DATETIME(6) NOT NULL,
    expires_at DATETIME(6) NULL,
    INDEX idx_weather_observed (observed_at),
    INDEX idx_weather_expiry (expires_at)
);

CREATE TABLE decision_context (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    environment_json JSON NOT NULL,
    weather_json JSON NOT NULL,
    calendar_json JSON NOT NULL,
    budget_json JSON NOT NULL,
    comfort_json JSON NOT NULL,
    devices_json JSON NOT NULL,
    automation_json JSON NOT NULL,
    memory_json JSON NOT NULL,
    full_context_json JSON NOT NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    INDEX idx_decision_context_time (created_at)
);

CREATE TABLE decision_history (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    context_id BIGINT UNSIGNED NOT NULL,
    input_json JSON NOT NULL,
    analysis_json JSON NOT NULL,
    recommendation VARCHAR(500) NOT NULL,
    confidence DECIMAL(5,4) NOT NULL,
    explanation VARCHAR(1000) NOT NULL,
    suggested_tool_json JSON NULL,
    execution_json JSON NOT NULL,
    source VARCHAR(64) NOT NULL,
    created_at DATETIME(6) NOT NULL,
    CONSTRAINT fk_decision_history_context
        FOREIGN KEY (context_id) REFERENCES decision_context(id),
    INDEX idx_decision_history_time (created_at),
    INDEX idx_decision_history_confidence (confidence, created_at),
    INDEX idx_decision_history_source (source, created_at)
);

INSERT INTO energy_budget
    (budget_date, period, budget_kwh, used_kwh, status, source)
VALUES (UTC_DATE(), 'daily', 12.000, 4.200, 'ok', 'mock')
ON DUPLICATE KEY UPDATE budget_kwh=VALUES(budget_kwh);

INSERT INTO comfort_preferences
    (profile_key, preferred_temperature, preferred_humidity,
     sleep_temperature, away_temperature, source)
VALUES ('default', 26.00, 60.00, 27.00, 29.00, 'mock')
ON DUPLICATE KEY UPDATE profile_key=VALUES(profile_key);
