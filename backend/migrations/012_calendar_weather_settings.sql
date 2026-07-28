CREATE TABLE IF NOT EXISTS user_preferences (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    profile_key VARCHAR(64) NOT NULL DEFAULT 'default',
    preferred_temperature DECIMAL(5,2) NOT NULL DEFAULT 26.00,
    preferred_humidity DECIMAL(5,2) NOT NULL DEFAULT 60.00,
    sleep_temperature DECIMAL(5,2) NOT NULL DEFAULT 27.00,
    away_temperature DECIMAL(5,2) NOT NULL DEFAULT 29.00,
    auto_control BOOLEAN NOT NULL DEFAULT FALSE,
    auto_suggest BOOLEAN NOT NULL DEFAULT TRUE,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
        ON UPDATE CURRENT_TIMESTAMP(6),
    UNIQUE INDEX uq_user_preferences_profile (profile_key)
);

CREATE TABLE IF NOT EXISTS energy_settings (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    profile_key VARCHAR(64) NOT NULL DEFAULT 'default',
    monthly_budget DECIMAL(12,2) NOT NULL DEFAULT 2000.00,
    electricity_price_per_kwh DECIMAL(10,4) NOT NULL DEFAULT 3.5000,
    air_conditioner_power_w INT UNSIGNED NOT NULL DEFAULT 1100,
    fan_power_w INT UNSIGNED NOT NULL DEFAULT 60,
    light_power_w INT UNSIGNED NOT NULL DEFAULT 12,
    billing_start_day TINYINT UNSIGNED NOT NULL DEFAULT 1,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
        ON UPDATE CURRENT_TIMESTAMP(6),
    UNIQUE INDEX uq_energy_settings_profile (profile_key)
);

CREATE TABLE IF NOT EXISTS calendar_tokens (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    provider VARCHAR(32) NOT NULL,
    access_token TEXT NULL,
    refresh_token TEXT NULL,
    token_expiry DATETIME(6) NULL,
    scopes_json JSON NOT NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
        ON UPDATE CURRENT_TIMESTAMP(6),
    UNIQUE INDEX uq_calendar_token_provider (provider)
);

CREATE TABLE IF NOT EXISTS weather_cache (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    provider VARCHAR(64) NOT NULL,
    payload_json JSON NOT NULL,
    observed_at DATETIME(6) NOT NULL,
    fetched_at DATETIME(6) NOT NULL,
    expires_at DATETIME(6) NULL,
    INDEX idx_weather_observed (observed_at),
    INDEX idx_weather_expiry (expires_at)
);

INSERT INTO user_preferences (profile_key)
VALUES ('default')
ON DUPLICATE KEY UPDATE profile_key=VALUES(profile_key);

INSERT INTO energy_settings (profile_key)
VALUES ('default')
ON DUPLICATE KEY UPDATE profile_key=VALUES(profile_key);
