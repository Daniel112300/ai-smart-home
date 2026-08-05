UPDATE devices
SET adapter_type = 'esp32_http',
    controller_host = NULL,
    controller_port = NULL,
    control_path_on = '/ac/on',
    control_path_off = '/ac/off',
    status_path = '/health',
    controller_http_method = 'POST',
    timeout_seconds = 3,
    allow_simulation_when_offline = FALSE
WHERE device_id = 'air_conditioner';

UPDATE devices
SET adapter_type = 'esp32_http',
    controller_host = NULL,
    controller_port = NULL,
    control_path_on = '/light/on',
    control_path_off = '/light/off',
    status_path = '/health',
    controller_http_method = 'POST',
    timeout_seconds = 3,
    allow_simulation_when_offline = FALSE
WHERE device_id = 'living_room_light';

UPDATE devices
SET adapter_type = 'esp32_sensor',
    controller_host = NULL,
    controller_port = NULL,
    control_path_on = NULL,
    control_path_off = NULL,
    status_path = '/health',
    allow_simulation_when_offline = FALSE
WHERE device_id IN ('room_temperature', 'room_humidity', 'room_presence');

UPDATE devices
SET adapter_type = 'unconfigured',
    connection_status = 'not_configured',
    enabled = FALSE,
    controller_host = NULL,
    controller_port = NULL,
    control_path_on = NULL,
    control_path_off = NULL,
    allow_simulation_when_offline = FALSE
WHERE device_id IN ('bedroom_light', 'fan', 'relay_device');
