CREATE TABLE target (
    format VARCHAR(50) NOT NULL,
    month CHAR(7) NOT NULL,
    kpi_id VARCHAR(32) NOT NULL,
    target_value DECIMAL(14, 4) NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_target PRIMARY KEY (format, month, kpi_id),
    CONSTRAINT chk_target_month_format CHECK (month REGEXP '^[0-9]{4}-(0[1-9]|1[0-2])$'),
    CONSTRAINT chk_target_non_negative CHECK (target_value >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX idx_target_kpi_month
    ON target (kpi_id, month);


CREATE TABLE kpi_value (
    store_id VARCHAR(32) NOT NULL,
    business_date DATE NOT NULL,
    kpi_id VARCHAR(32) NOT NULL,
    kpi_version INT NOT NULL,
    value DECIMAL(14, 4) NULL,
    status VARCHAR(20) NOT NULL DEFAULT 'INCOMPLETE',
    computed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_kpi_value PRIMARY KEY (store_id, business_date, kpi_id, kpi_version),
    CONSTRAINT fk_kpi_value_store FOREIGN KEY (store_id)
        REFERENCES store (store_id)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    CONSTRAINT fk_kpi_value_definition FOREIGN KEY (kpi_id, kpi_version)
        REFERENCES kpi_definition (kpi_id, version)
        ON UPDATE CASCADE
        ON DELETE RESTRICT,
    CONSTRAINT chk_kpi_value_version CHECK (kpi_version >= 1),
    CONSTRAINT chk_kpi_value_status CHECK (
        status IN ('ON_TRACK', 'WATCH', 'OFF_TRACK', 'INCOMPLETE', 'NO_TARGET')
    ),
    CONSTRAINT chk_kpi_value_null_consistency CHECK (
        value IS NOT NULL OR status NOT IN ('ON_TRACK', 'WATCH', 'OFF_TRACK')
    )
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE INDEX idx_kpi_value_date_kpi
    ON kpi_value (business_date, kpi_id, kpi_version);