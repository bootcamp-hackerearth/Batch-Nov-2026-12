CREATE TABLE IF NOT EXISTS store (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    store_id VARCHAR(64) NOT NULL,
    name VARCHAR(200) NOT NULL,
    format VARCHAR(64) NOT NULL,
    region VARCHAR(100) NOT NULL,
    area_sqft DECIMAL(12, 2) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_store PRIMARY KEY (id),
    CONSTRAINT uq_store_code UNIQUE (store_id),
    CONSTRAINT chk_store_area_positive CHECK (area_sqft > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_store_format_region
    ON store (format, region);