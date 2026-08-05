CREATE TABLE IF NOT EXISTS ports (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    port_key VARCHAR(32) NOT NULL UNIQUE,
    display_name VARCHAR(64) NOT NULL,
    controller_id VARCHAR(64) NOT NULL,
    physical_interface VARCHAR(32) NOT NULL,
    gpio_number INT NULL,
    secondary_gpio_number INT NULL,
    supported_device_types_json JSON NOT NULL,
    supported_capabilities_json JSON NOT NULL,
    electrical_mode VARCHAR(32) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'available',
    assigned_device_id VARCHAR(64) NULL,
    metadata_json JSON NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    CONSTRAINT fk_ports_assigned_device
        FOREIGN KEY (assigned_device_id) REFERENCES devices(device_id),
    INDEX idx_ports_status (status),
    INDEX idx_ports_gpio (gpio_number),
    INDEX idx_ports_secondary_gpio (secondary_gpio_number)
);

ALTER TABLE devices
    ADD COLUMN id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT UNIQUE FIRST,
    ADD COLUMN device_key VARCHAR(64) NULL UNIQUE AFTER device_id,
    ADD COLUMN category VARCHAR(64) NULL AFTER device_type,
    ADD COLUMN connection_type VARCHAR(32) NULL AFTER category,
    ADD COLUMN assigned_port_id BIGINT UNSIGNED NULL AFTER allow_simulation_when_offline,
    ADD COLUMN provisioning_source VARCHAR(32) NOT NULL DEFAULT 'built_in' AFTER assigned_port_id,
    ADD COLUMN provisioning_status VARCHAR(32) NOT NULL DEFAULT 'active' AFTER provisioning_source,
    ADD COLUMN metadata_json JSON NULL AFTER provisioning_status,
    ADD COLUMN provisioning_error_code VARCHAR(64) NULL AFTER metadata_json,
    ADD COLUMN provisioning_error_message VARCHAR(500) NULL AFTER provisioning_error_code,
    ADD COLUMN skill_reference VARCHAR(255) NULL AFTER provisioning_error_message,
    ADD COLUMN test_passed BOOLEAN NOT NULL DEFAULT FALSE AFTER skill_reference,
    ADD CONSTRAINT fk_devices_assigned_port
        FOREIGN KEY (assigned_port_id) REFERENCES ports(id),
    ADD INDEX idx_devices_registry_status (provisioning_status, enabled),
    ADD INDEX idx_devices_type (device_type);

UPDATE devices
SET device_key = device_id,
    category = CASE
        WHEN device_type IN ('light', 'relay', 'fan') THEN 'actuator'
        WHEN device_type = 'ir_device' THEN 'infrared'
        ELSE 'other'
    END,
    connection_type = 'wired',
    provisioning_source = 'built_in',
    provisioning_status = 'active',
    test_passed = TRUE
WHERE device_key IS NULL;

ALTER TABLE device_capabilities
    ADD COLUMN id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT UNIQUE FIRST,
    ADD COLUMN properties_json JSON NULL AFTER capability_key,
    ADD COLUMN created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) AFTER properties_json;

INSERT IGNORE INTO device_capabilities (device_id, capability_key, properties_json) VALUES
    ('living_room_light', 'switch', JSON_OBJECT()),
    ('bedroom_light', 'switch', JSON_OBJECT()),
    ('fan', 'switch', JSON_OBJECT()),
    ('fan', 'fan_speed', JSON_OBJECT()),
    ('air_conditioner', 'switch', JSON_OBJECT()),
    ('air_conditioner', 'infrared_ac', JSON_OBJECT()),
    ('relay_device', 'switch', JSON_OBJECT());

CREATE TABLE IF NOT EXISTS device_provisioning_history (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    device_id VARCHAR(64) NOT NULL,
    port_id BIGINT UNSIGNED NULL,
    step VARCHAR(64) NOT NULL,
    status VARCHAR(32) NOT NULL,
    request_json JSON NULL,
    response_json JSON NULL,
    error_code VARCHAR(64) NULL,
    message VARCHAR(500) NOT NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    CONSTRAINT fk_provisioning_history_device
        FOREIGN KEY (device_id) REFERENCES devices(device_id),
    CONSTRAINT fk_provisioning_history_port
        FOREIGN KEY (port_id) REFERENCES ports(id),
    INDEX idx_provisioning_device_time (device_id, created_at),
    INDEX idx_provisioning_status (status)
);

INSERT INTO ports
    (port_key, display_name, controller_id, physical_interface, gpio_number,
     secondary_gpio_number, supported_device_types_json,
     supported_capabilities_json, electrical_mode, status, metadata_json)
VALUES
    ('PORT_A', 'PORT A', 'esp32_s3_primary', 'gpio', 4, NULL,
     JSON_ARRAY('relay_light', 'relay', 'fan', 'other'),
     JSON_ARRAY('switch', 'dimmer', 'fan_speed'), 'digital_output', 'available',
     JSON_OBJECT('development_mapping', TRUE, 'requires_hardware_confirmation', TRUE)),
    ('PORT_B', 'PORT B', 'esp32_s3_primary', 'gpio', 5, NULL,
     JSON_ARRAY('relay_light', 'relay', 'fan', 'other'),
     JSON_ARRAY('switch', 'dimmer', 'fan_speed'), 'pwm', 'available',
     JSON_OBJECT('development_mapping', TRUE, 'requires_hardware_confirmation', TRUE)),
    ('PORT_C', 'PORT C', 'esp32_s3_primary', 'i2c', 8, 9,
     JSON_ARRAY('sensor', 'temperature_humidity_sensor', 'other'),
     JSON_ARRAY('temperature_sensor', 'humidity_sensor', 'presence_sensor'),
     'sensor_bus', 'available',
     JSON_OBJECT('development_mapping', TRUE, 'requires_hardware_confirmation', TRUE)),
    ('PORT_D', 'PORT D', 'esp32_s3_primary', 'rmt', 10, NULL,
     JSON_ARRAY('ir_device', 'other'),
     JSON_ARRAY('switch', 'infrared_ac'), 'infrared', 'available',
     JSON_OBJECT('development_mapping', TRUE, 'requires_hardware_confirmation', TRUE))
ON DUPLICATE KEY UPDATE display_name = VALUES(display_name);
