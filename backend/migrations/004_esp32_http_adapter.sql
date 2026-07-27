ALTER TABLE devices
    ADD COLUMN adapter_type VARCHAR(32) NOT NULL DEFAULT 'mock' AFTER enabled,
    ADD COLUMN controller_host VARCHAR(255) NULL AFTER adapter_type,
    ADD COLUMN controller_port INT UNSIGNED NULL AFTER controller_host,
    ADD COLUMN control_path_on VARCHAR(255) NULL AFTER controller_port,
    ADD COLUMN control_path_off VARCHAR(255) NULL AFTER control_path_on,
    ADD COLUMN status_path VARCHAR(255) NULL AFTER control_path_off,
    ADD COLUMN controller_http_method VARCHAR(8) NOT NULL DEFAULT 'GET' AFTER status_path,
    ADD COLUMN timeout_seconds DECIMAL(6, 2) NULL AFTER controller_http_method,
    ADD COLUMN allow_simulation_when_offline BOOLEAN NULL AFTER timeout_seconds;

ALTER TABLE control_history
    ADD COLUMN adapter_type VARCHAR(32) NULL AFTER message,
    ADD COLUMN simulated BOOLEAN NULL AFTER adapter_type,
    ADD COLUMN controller_status VARCHAR(32) NULL AFTER simulated;

UPDATE devices
SET adapter_type = 'mock',
    status_path = COALESCE(status_path, '/health'),
    controller_http_method = 'GET',
    timeout_seconds = COALESCE(timeout_seconds, 3),
    allow_simulation_when_offline = TRUE
WHERE device_id IN ('living_room_light', 'bedroom_light', 'relay_device');

UPDATE devices
SET adapter_type = 'esp32_http',
    control_path_on = '/fan/on',
    control_path_off = '/fan/off',
    status_path = '/health',
    controller_http_method = 'GET',
    timeout_seconds = COALESCE(timeout_seconds, 3),
    allow_simulation_when_offline = TRUE
WHERE device_id = 'fan';

UPDATE devices
SET adapter_type = 'esp32_http',
    control_path_on = '/ac/on',
    control_path_off = '/ac/off',
    status_path = '/health',
    controller_http_method = 'GET',
    timeout_seconds = COALESCE(timeout_seconds, 3),
    allow_simulation_when_offline = TRUE
WHERE device_id = 'air_conditioner';
