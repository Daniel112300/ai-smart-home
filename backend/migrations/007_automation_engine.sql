ALTER TABLE automation_rules
    ADD COLUMN rule_key VARCHAR(100) NULL AFTER automation_id,
    ADD COLUMN description VARCHAR(500) NOT NULL DEFAULT '' AFTER name,
    ADD COLUMN trigger_type VARCHAR(32) NOT NULL DEFAULT 'manual' AFTER enabled,
    ADD COLUMN conditions_json JSON NULL AFTER trigger_type,
    ADD COLUMN actions_json JSON NULL AFTER conditions_json,
    ADD COLUMN condition_logic VARCHAR(8) NOT NULL DEFAULT 'all' AFTER actions_json,
    ADD COLUMN cooldown_seconds INT UNSIGNED NOT NULL DEFAULT 300 AFTER condition_logic,
    ADD COLUMN priority INT NOT NULL DEFAULT 100 AFTER cooldown_seconds,
    ADD COLUMN timezone VARCHAR(64) NOT NULL DEFAULT 'Asia/Taipei' AFTER priority,
    ADD COLUMN start_time TIME NULL AFTER timezone,
    ADD COLUMN end_time TIME NULL AFTER start_time,
    ADD COLUMN days_of_week_json JSON NULL AFTER end_time,
    ADD COLUMN last_evaluated_at DATETIME(6) NULL AFTER days_of_week_json,
    ADD COLUMN last_triggered_at DATETIME(6) NULL AFTER last_evaluated_at,
    ADD COLUMN next_run_at DATETIME(6) NULL AFTER last_triggered_at,
    ADD COLUMN development_seed BOOLEAN NOT NULL DEFAULT FALSE AFTER next_run_at,
    ADD COLUMN updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
        ON UPDATE CURRENT_TIMESTAMP(6) AFTER created_at,
    ADD UNIQUE INDEX uq_automation_rule_key (rule_key),
    ADD INDEX idx_automation_enabled_trigger (enabled, trigger_type, priority),
    ADD INDEX idx_automation_next_run (next_run_at);

UPDATE automation_rules
SET rule_key = CONCAT('legacy_rule_', automation_id),
    conditions_json = JSON_ARRAY(
        JSON_OBJECT(
            'source', 'environment',
            'field', 'temperature',
            'operator', 'greater_than',
            'value', 999
        )
    ),
    actions_json = JSON_ARRAY(
        JSON_OBJECT(
            'type', 'device_control',
            'device_key', 'air_conditioner',
            'action', 'turn_off'
        )
    ),
    days_of_week_json = JSON_ARRAY(),
    enabled = FALSE,
    development_seed = TRUE
WHERE rule_key IS NULL;

ALTER TABLE automation_rules
    MODIFY COLUMN rule_key VARCHAR(100) NOT NULL,
    MODIFY COLUMN conditions_json JSON NOT NULL,
    MODIFY COLUMN actions_json JSON NOT NULL,
    MODIFY COLUMN days_of_week_json JSON NOT NULL;

CREATE TABLE automation_executions (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    rule_id BIGINT UNSIGNED NOT NULL,
    trigger_type VARCHAR(32) NOT NULL,
    trigger_source VARCHAR(64) NOT NULL,
    status VARCHAR(32) NOT NULL,
    condition_result JSON NULL,
    context_json JSON NULL,
    started_at DATETIME(6) NOT NULL,
    completed_at DATETIME(6) NULL,
    error_code VARCHAR(64) NULL,
    message VARCHAR(500) NOT NULL,
    CONSTRAINT fk_automation_execution_rule
        FOREIGN KEY (rule_id) REFERENCES automation_rules(automation_id),
    INDEX idx_automation_execution_rule_time (rule_id, started_at),
    INDEX idx_automation_execution_status_time (status, started_at),
    INDEX idx_automation_execution_trigger (trigger_type, started_at),
    INDEX idx_automation_execution_error (error_code, started_at)
);

CREATE TABLE automation_execution_actions (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    execution_id BIGINT UNSIGNED NOT NULL,
    device_id VARCHAR(64) NULL,
    action VARCHAR(64) NOT NULL,
    previous_state VARCHAR(64) NULL,
    requested_state VARCHAR(64) NULL,
    result VARCHAR(32) NOT NULL,
    error_code VARCHAR(64) NULL,
    message VARCHAR(500) NOT NULL,
    control_history_id BIGINT UNSIGNED NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    CONSTRAINT fk_automation_action_execution
        FOREIGN KEY (execution_id) REFERENCES automation_executions(id),
    CONSTRAINT fk_automation_action_device
        FOREIGN KEY (device_id) REFERENCES devices(device_id),
    CONSTRAINT fk_automation_action_control_history
        FOREIGN KEY (control_history_id) REFERENCES control_history(control_history_id),
    INDEX idx_automation_action_execution (execution_id),
    INDEX idx_automation_action_device_time (device_id, created_at),
    INDEX idx_automation_action_result_time (result, created_at)
);

CREATE TABLE automation_engine_status (
    singleton_id TINYINT UNSIGNED PRIMARY KEY,
    scheduler_status VARCHAR(32) NOT NULL DEFAULT 'not_started',
    last_evaluation_at DATETIME(6) NULL,
    last_successful_run_at DATETIME(6) NULL,
    last_failed_run_at DATETIME(6) NULL,
    last_error_code VARCHAR(64) NULL,
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
        ON UPDATE CURRENT_TIMESTAMP(6),
    CONSTRAINT chk_automation_engine_singleton CHECK (singleton_id = 1)
);

INSERT INTO automation_engine_status (singleton_id) VALUES (1);

INSERT INTO automation_rules
    (rule_key, name, description, enabled, trigger_text, condition_text,
     action_text, last_result, trigger_type, conditions_json, actions_json,
     condition_logic, cooldown_seconds, priority, timezone, days_of_week_json,
     development_seed)
VALUES
    ('high_temperature_ac_on', '高溫自動開冷氣', '溫度高於 28°C 時開啟冷氣。',
     FALSE, 'sensor_change', 'temperature > 28', 'turn_on air_conditioner',
     '尚未執行', 'sensor_change',
     JSON_ARRAY(JSON_OBJECT('source','environment','field','temperature',
       'operator','greater_than','value',28)),
     JSON_ARRAY(JSON_OBJECT('type','device_control','device_key','air_conditioner',
       'action','turn_on')), 'all', 300, 100, 'Asia/Taipei', JSON_ARRAY(), TRUE),
    ('low_temperature_ac_off', '低溫自動關冷氣', '溫度低於 26°C 時關閉冷氣。',
     FALSE, 'sensor_change', 'temperature < 26', 'turn_off air_conditioner',
     '尚未執行', 'sensor_change',
     JSON_ARRAY(JSON_OBJECT('source','environment','field','temperature',
       'operator','less_than','value',26)),
     JSON_ARRAY(JSON_OBJECT('type','device_control','device_key','air_conditioner',
       'action','turn_off')), 'all', 300, 110, 'Asia/Taipei', JSON_ARRAY(), TRUE),
    ('no_presence_ac_off', '無人自動關冷氣', '偵測無人時關閉冷氣。',
     FALSE, 'sensor_change', 'presence = false', 'turn_off air_conditioner',
     '尚未執行', 'sensor_change',
     JSON_ARRAY(JSON_OBJECT('source','environment','field','presence',
       'operator','equals','value',FALSE)),
     JSON_ARRAY(JSON_OBJECT('type','device_control','device_key','air_conditioner',
       'action','turn_off')), 'all', 300, 120, 'Asia/Taipei', JSON_ARRAY(), TRUE),
    ('night_all_off', '夜間關閉設備', '每天 23:00 後關閉客廳燈。',
     FALSE, 'schedule', 'local_time between 23:00 and 23:59',
     'turn_off living_room_light', '尚未執行', 'schedule',
     JSON_ARRAY(JSON_OBJECT('source','time','field','local_time','operator','between',
       'value',JSON_OBJECT('start','23:00','end','23:59'))),
     JSON_ARRAY(JSON_OBJECT('type','device_control','device_key','living_room_light',
       'action','turn_off')), 'all', 300, 130, 'Asia/Taipei', JSON_ARRAY(), TRUE);
