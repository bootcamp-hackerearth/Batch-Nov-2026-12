CREATE TABLE IF NOT EXISTS store_daily_input (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    store_id VARCHAR(64) NOT NULL,
    business_date DATE NOT NULL,
    net_sales DECIMAL(14, 2) NOT NULL,
    transactions INT NOT NULL,
    units_sold INT NOT NULL,
    footfall INT NOT NULL,
    labour_cost DECIMAL(14, 2) NOT NULL,
    shrink_value DECIMAL(14, 2) NOT NULL,
    active_skus INT NOT NULL,
    in_stock_skus INT NOT NULL,
    missing_pos_flag BOOLEAN NOT NULL DEFAULT FALSE,
    missing_footfall_flag BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_store_daily_input PRIMARY KEY (id),
    CONSTRAINT uq_store_daily_input_store_date UNIQUE (store_id, business_date),
    CONSTRAINT fk_store_daily_input_store FOREIGN KEY (store_id) REFERENCES store (store_id),
    CONSTRAINT chk_sdi_non_negative CHECK (
        net_sales >= 0
        AND transactions >= 0
        AND units_sold >= 0
        AND footfall >= 0
        AND labour_cost >= 0
        AND shrink_value >= 0
        AND active_skus >= 0
        AND in_stock_skus >= 0
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_store_daily_input_date
    ON store_daily_input (business_date, store_id);