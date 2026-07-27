CREATE TABLE IF NOT EXISTS devices (
    device_id VARCHAR(64) PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    device_type VARCHAR(64) NOT NULL,
    location VARCHAR(100) NOT NULL,
    status VARCHAR(32) NOT NULL,
    connection_status VARCHAR(32) NOT NULL,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
);

CREATE TABLE IF NOT EXISTS device_capabilities (
    device_id VARCHAR(64) NOT NULL,
    capability_key VARCHAR(64) NOT NULL,
    PRIMARY KEY (device_id, capability_key),
    CONSTRAINT fk_device_capabilities_device
        FOREIGN KEY (device_id) REFERENCES devices(device_id)
);

CREATE TABLE IF NOT EXISTS sensor_readings (
    sensor_reading_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    metric VARCHAR(32) NOT NULL,
    value DECIMAL(12, 4) NOT NULL,
    unit VARCHAR(16),
    recorded_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    INDEX idx_sensor_metric_time (metric, recorded_at)
);

CREATE TABLE IF NOT EXISTS automation_rules (
    automation_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    trigger_text VARCHAR(255) NOT NULL,
    condition_text VARCHAR(255) NOT NULL,
    action_text VARCHAR(255) NOT NULL,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    last_result VARCHAR(255) NOT NULL DEFAULT '尚未執行',
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
);

CREATE TABLE IF NOT EXISTS control_history (
    control_history_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    device_id VARCHAR(64),
    action VARCHAR(64) NOT NULL,
    result_status VARCHAR(32) NOT NULL,
    message VARCHAR(500) NOT NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    CONSTRAINT fk_control_history_device
        FOREIGN KEY (device_id) REFERENCES devices(device_id),
    INDEX idx_control_history_time (created_at)
);

CREATE TABLE IF NOT EXISTS automation_history (
    automation_history_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    automation_id BIGINT UNSIGNED NOT NULL,
    result_status VARCHAR(32) NOT NULL,
    message VARCHAR(500) NOT NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    CONSTRAINT fk_automation_history_rule
        FOREIGN KEY (automation_id) REFERENCES automation_rules(automation_id)
);

CREATE TABLE IF NOT EXISTS ai_interactions (
    ai_interaction_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    user_message TEXT NOT NULL,
    assistant_message TEXT NOT NULL,
    task_status VARCHAR(32),
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
);

CREATE TABLE IF NOT EXISTS system_events (
    system_event_id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    event_type VARCHAR(64) NOT NULL,
    severity VARCHAR(32) NOT NULL,
    message VARCHAR(500) NOT NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
);

CREATE TABLE IF NOT EXISTS settings (
    setting_key VARCHAR(128) PRIMARY KEY,
    setting_value VARCHAR(500) NOT NULL,
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
);
