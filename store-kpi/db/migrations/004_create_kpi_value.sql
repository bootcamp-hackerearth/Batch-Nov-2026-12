CREATE TABLE IF NOT EXISTS kpi_value (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    store_id VARCHAR(64) NOT NULL,
    kpi_id VARCHAR(64) NOT NULL,
    version INT NOT NULL,
    business_date DATE NOT NULL,
    value DECIMAL(18, 6) NOT NULL,
    status VARCHAR(32) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_kpi_value PRIMARY KEY (id),
    CONSTRAINT uq_kpi_value_store_kpi_ver_date UNIQUE (store_id, kpi_id, version, business_date),
    CONSTRAINT fk_kpi_value_store FOREIGN KEY (store_id) REFERENCES store (store_id),
    CONSTRAINT chk_kpi_value_version_positive CHECK (version > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_kpi_value_date_kpi
    ON kpi_value (business_date, kpi_id);