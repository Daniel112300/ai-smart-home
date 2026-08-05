CREATE TABLE ai_chat_sessions (
    session_id CHAR(32) PRIMARY KEY,
    title VARCHAR(200) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'active',
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
        ON UPDATE CURRENT_TIMESTAMP(6),
    INDEX idx_ai_sessions_updated (updated_at)
);

CREATE TABLE ai_chat_messages (
    id BIGINT UNSIGNED AUTO_INCREMENT PRIMARY KEY,
    session_id CHAR(32) NOT NULL,
    role ENUM('user','assistant','tool','system_event') NOT NULL,
    content TEXT NOT NULL,
    provider VARCHAR(32) NULL,
    model VARCHAR(100) NULL,
    response_id VARCHAR(100) NULL,
    tool_call_id VARCHAR(100) NULL,
    input_tokens INT UNSIGNED NULL,
    output_tokens INT UNSIGNED NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'completed',
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    CONSTRAINT fk_ai_message_session FOREIGN KEY (session_id)
        REFERENCES ai_chat_sessions(session_id),
    INDEX idx_ai_messages_session_time (session_id, created_at),
    INDEX idx_ai_messages_response (response_id)
);

CREATE TABLE ai_pending_actions (
    action_id CHAR(32) PRIMARY KEY,
    session_id CHAR(32) NOT NULL,
    message_id BIGINT UNSIGNED NULL,
    response_id VARCHAR(100) NULL,
    tool_call_id VARCHAR(100) NOT NULL,
    tool_name VARCHAR(64) NOT NULL,
    arguments_json JSON NOT NULL,
    result_json JSON NULL,
    status ENUM('pending','confirmed','rejected','executing','succeeded','failed','expired')
        NOT NULL DEFAULT 'pending',
    error_code VARCHAR(64) NULL,
    idempotency_key VARCHAR(100) NOT NULL,
    expires_at DATETIME(6) NOT NULL,
    confirmed_at DATETIME(6) NULL,
    rejected_at DATETIME(6) NULL,
    executed_at DATETIME(6) NULL,
    created_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
    updated_at DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6)
        ON UPDATE CURRENT_TIMESTAMP(6),
    CONSTRAINT fk_ai_action_session FOREIGN KEY (session_id)
        REFERENCES ai_chat_sessions(session_id),
    CONSTRAINT fk_ai_action_message FOREIGN KEY (message_id)
        REFERENCES ai_chat_messages(id),
    UNIQUE INDEX uq_ai_action_idempotency (idempotency_key),
    INDEX idx_ai_action_session_status (session_id, status),
    INDEX idx_ai_action_expiry (status, expires_at)
);
