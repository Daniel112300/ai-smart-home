INSERT INTO devices
    (device_id, name, device_type, location, status, connection_status, enabled)
VALUES
    ('living_room_light', '客廳燈', 'light', '客廳', 'off', 'online', TRUE),
    ('bedroom_light', '臥室燈', 'light', '臥室', 'off', 'online', TRUE),
    ('fan', '循環風扇', 'fan', '客廳', 'on', 'online', TRUE),
    ('air_conditioner', '冷氣', 'ir_device', '客廳', 'off', 'online', TRUE),
    ('relay_device', 'Relay Device', 'relay', '設備區', 'off', 'online', TRUE)
ON DUPLICATE KEY UPDATE name = VALUES(name);

INSERT IGNORE INTO device_capabilities (device_id, capability_key) VALUES
    ('living_room_light', 'turn_on'), ('living_room_light', 'turn_off'),
    ('bedroom_light', 'turn_on'), ('bedroom_light', 'turn_off'),
    ('fan', 'turn_on'), ('fan', 'turn_off'),
    ('air_conditioner', 'turn_on'), ('air_conditioner', 'turn_off'),
    ('air_conditioner', 'set_temperature'),
    ('relay_device', 'turn_on'), ('relay_device', 'turn_off');

INSERT INTO sensor_readings (metric, value, unit) VALUES
    ('temperature', 27.2, '°C'),
    ('humidity', 63, '%'),
    ('presence', 1, NULL);

INSERT INTO automation_rules
    (name, trigger_text, condition_text, action_text, enabled)
VALUES
    ('高溫有人自動開冷氣', 'presence = true', 'temperature > 26', '開啟冷氣', TRUE),
    ('無人自動關冷氣', 'presence = false', 'air_conditioner = on', '關閉冷氣', TRUE),
    ('低溫自動關冷氣', 'temperature < 25', 'air_conditioner = on', '關閉冷氣', TRUE);

INSERT INTO settings (setting_key, setting_value) VALUES
    ('system_mode', 'auto'),
    ('temperature_threshold', '26'),
    ('language', 'zh-TW'),
    ('authentication', '待確認'),
    ('notifications', '待確認')
ON DUPLICATE KEY UPDATE setting_value = VALUES(setting_value);
