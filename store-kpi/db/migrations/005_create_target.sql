CREATE TABLE IF NOT EXISTS target (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    store_id VARCHAR(64) NOT NULL,
    kpi_id VARCHAR(64) NOT NULL,
    period_start DATE NOT NULL,
    period_end DATE NOT NULL,
    target_value DECIMAL(18, 6) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_target PRIMARY KEY (id),
    CONSTRAINT uq_target_store_kpi_period UNIQUE (store_id, kpi_id, period_start, period_end),
    CONSTRAINT fk_target_store FOREIGN KEY (store_id) REFERENCES store (store_id),
    CONSTRAINT chk_target_period_valid CHECK (period_end >= period_start)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_target_kpi_period
    ON target (kpi_id, period_start, period_end);