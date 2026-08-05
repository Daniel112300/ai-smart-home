ALTER TABLE devices
    ADD COLUMN current_state VARCHAR(32) NULL AFTER location;

UPDATE devices
SET current_state = status
WHERE current_state IS NULL;

ALTER TABLE control_history
    ADD COLUMN previous_state VARCHAR(32) NULL AFTER action,
    ADD COLUMN new_state VARCHAR(32) NULL AFTER previous_state,
    ADD COLUMN source VARCHAR(32) NOT NULL DEFAULT 'legacy' AFTER new_state,
    ADD COLUMN result VARCHAR(32) NOT NULL DEFAULT 'success' AFTER source,
    ADD COLUMN error_code VARCHAR(64) NULL AFTER result;

CREATE INDEX idx_control_history_device_time
    ON control_history (device_id, created_at);
