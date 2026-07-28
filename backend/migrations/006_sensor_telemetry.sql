ALTER TABLE sensor_readings
    ADD COLUMN device_id VARCHAR(64) NULL AFTER sensor_reading_id,
    ADD COLUMN sensor_key VARCHAR(64) NULL AFTER device_id,
    ADD COLUMN capability_key VARCHAR(64) NULL AFTER sensor_key,
    ADD COLUMN value_numeric DECIMAL(12, 4) NULL AFTER value,
    ADD COLUMN value_boolean BOOLEAN NULL AFTER value_numeric,
    ADD COLUMN value_text VARCHAR(500) NULL AFTER value_boolean,
    ADD COLUMN quality VARCHAR(32) NULL AFTER unit,
    ADD COLUMN controller_id VARCHAR(64) NULL AFTER quality,
    ADD COLUMN source VARCHAR(32) NULL AFTER controller_id,
    ADD COLUMN measured_at DATETIME(6) NULL AFTER source,
    ADD COLUMN received_at DATETIME(6) NULL AFTER measured_at,
    ADD COLUMN raw_payload_json JSON NULL AFTER received_at,
    ADD COLUMN idempotency_key VARCHAR(128) NULL AFTER raw_payload_json,
    ADD CONSTRAINT fk_sensor_readings_device
        FOREIGN KEY (device_id) REFERENCES devices(device_id),
    ADD UNIQUE INDEX uq_sensor_idempotency (idempotency_key),
    ADD INDEX idx_sensor_key_measured (sensor_key, measured_at),
    ADD INDEX idx_sensor_capability_measured (capability_key, measured_at),
    ADD INDEX idx_sensor_controller_measured (controller_id, measured_at),
    ADD INDEX idx_sensor_quality (quality);

CREATE TABLE IF NOT EXISTS sensor_status (
    sensor_device_id VARCHAR(64) PRIMARY KEY,
    status VARCHAR(32) NOT NULL DEFAULT 'unknown',
    last_seen_at DATETIME(6) NULL,
    last_valid_reading_at DATETIME(6) NULL,
    last_error_code VARCHAR(64) NULL,
    last_error_message VARCHAR(500) NULL,
    consecutive_failures INT UNSIGNED NOT NULL DEFAULT 0,
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    CONSTRAINT fk_sensor_status_device
        FOREIGN KEY (sensor_device_id) REFERENCES devices(device_id),
    INDEX idx_sensor_status_state (status),
    INDEX idx_sensor_status_seen (last_seen_at)
);

CREATE TABLE IF NOT EXISTS controller_status (
    controller_id VARCHAR(64) PRIMARY KEY,
    status VARCHAR(32) NOT NULL DEFAULT 'unknown',
    firmware_version VARCHAR(64) NULL,
    uptime_seconds BIGINT UNSIGNED NULL,
    wifi_rssi INT NULL,
    free_heap BIGINT UNSIGNED NULL,
    response_time_ms DECIMAL(10, 2) NULL,
    last_seen_at DATETIME(6) NULL,
    last_checked_at DATETIME(6) NULL,
    last_error_code VARCHAR(64) NULL,
    metadata_json JSON NULL,
    INDEX idx_controller_status_state (status),
    INDEX idx_controller_status_checked (last_checked_at)
);

INSERT INTO devices
    (device_id, device_key, name, device_type, category, connection_type,
     location, status, current_state, connection_status, enabled, adapter_type,
     assigned_port_id, provisioning_source, provisioning_status, metadata_json,
     test_passed, created_at, updated_at)
VALUES
    ('room_temperature', 'room_temperature', '室內溫度感測器', 'sensor', 'sensor',
     'wired', '客廳', 'unknown', 'unknown', 'unknown', TRUE, 'mock', NULL,
     'built_in', 'active', JSON_OBJECT('telemetry_sensor', TRUE), TRUE,
     UTC_TIMESTAMP(6), UTC_TIMESTAMP(6)),
    ('room_humidity', 'room_humidity', '室內濕度感測器', 'sensor', 'sensor',
     'wired', '客廳', 'unknown', 'unknown', 'unknown', TRUE, 'mock', NULL,
     'built_in', 'active', JSON_OBJECT('telemetry_sensor', TRUE), TRUE,
     UTC_TIMESTAMP(6), UTC_TIMESTAMP(6)),
    ('room_presence', 'room_presence', '人體存在感測器', 'sensor', 'sensor',
     'wired', '客廳', 'unknown', 'unknown', 'unknown', TRUE, 'mock', NULL,
     'built_in', 'active', JSON_OBJECT('telemetry_sensor', TRUE), TRUE,
     UTC_TIMESTAMP(6), UTC_TIMESTAMP(6))
ON DUPLICATE KEY UPDATE name = VALUES(name);

INSERT IGNORE INTO device_capabilities
    (device_id, capability_key, properties_json)
VALUES
    ('room_temperature', 'temperature_sensor', JSON_OBJECT('unit', 'celsius')),
    ('room_humidity', 'humidity_sensor', JSON_OBJECT('unit', 'percent')),
    ('room_presence', 'presence_sensor', JSON_OBJECT('unit', 'boolean'));

INSERT IGNORE INTO sensor_status (sensor_device_id, status)
VALUES
    ('room_temperature', 'unknown'),
    ('room_humidity', 'unknown'),
    ('room_presence', 'unknown');

INSERT IGNORE INTO controller_status (controller_id, status, metadata_json)
VALUES
    ('smart_box_01', 'unknown', JSON_OBJECT('development_controller', TRUE));
