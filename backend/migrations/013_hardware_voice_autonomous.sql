CREATE TABLE IF NOT EXISTS autonomous_settings (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    profile_key VARCHAR(64) NOT NULL DEFAULT 'default',
    enabled BOOLEAN NOT NULL DEFAULT FALSE,
    mode ENUM('suggest_only','safe_auto','full_auto') NOT NULL DEFAULT 'suggest_only',
    check_interval_seconds INT UNSIGNED NOT NULL DEFAULT 60,
    allowed_devices_json JSON NOT NULL,
    allowed_actions_json JSON NOT NULL,
    quiet_hours_start TIME NULL,
    quiet_hours_end TIME NULL,
    minimum_confidence DECIMAL(5,4) NOT NULL DEFAULT 0.85,
    cooldown_minutes INT UNSIGNED NOT NULL DEFAULT 30,
    daily_maximum_actions INT UNSIGNED NOT NULL DEFAULT 10,
    notify_before_action BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
        ON UPDATE CURRENT_TIMESTAMP(6),
    UNIQUE INDEX uq_autonomous_profile (profile_key)
);

CREATE TABLE IF NOT EXISTS autonomous_events (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    event_key VARCHAR(64) NOT NULL,
    event_type VARCHAR(64) NOT NULL,
    status VARCHAR(32) NOT NULL,
    context_json JSON NOT NULL,
    recommendation VARCHAR(500) NULL,
    confidence DECIMAL(5,4) NULL,
    action_json JSON NULL,
    blocked_reason VARCHAR(255) NULL,
    reasoning_summary VARCHAR(1000) NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    UNIQUE INDEX uq_autonomous_event_key (event_key),
    INDEX idx_autonomous_event_time (created_at),
    INDEX idx_autonomous_event_type_status (event_type, status)
);

CREATE TABLE IF NOT EXISTS voice_requests (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    request_id CHAR(32) NOT NULL,
    source VARCHAR(32) NOT NULL,
    transcript TEXT NULL,
    status VARCHAR(32) NOT NULL,
    provider VARCHAR(32) NOT NULL,
    duration_ms DECIMAL(12,2) NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    UNIQUE INDEX uq_voice_request_id (request_id),
    INDEX idx_voice_request_time (created_at)
);

CREATE TABLE IF NOT EXISTS hardware_sync_logs (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    provider VARCHAR(32) NOT NULL,
    status VARCHAR(32) NOT NULL,
    error_code VARCHAR(64) NULL,
    duration_ms DECIMAL(12,2) NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    INDEX idx_hardware_sync_time (created_at),
    INDEX idx_hardware_sync_status (status, created_at)
);

INSERT INTO autonomous_settings (
    profile_key, allowed_devices_json, allowed_actions_json
) VALUES (
    'default',
    JSON_ARRAY('air_conditioner','fan','living_room_light','bedroom_light'),
    JSON_ARRAY('turn_on','turn_off')
) ON DUPLICATE KEY UPDATE profile_key=VALUES(profile_key);
