CREATE TABLE IF NOT EXISTS kpi_definition (
    id BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
    kpi_id VARCHAR(100) NOT NULL,
    version INT NOT NULL,
    name VARCHAR(200) NOT NULL,
    formula_text VARCHAR(500) NOT NULL,
    unit VARCHAR(50) NOT NULL,
    higher_is_better BOOLEAN NOT NULL DEFAULT TRUE,
    owner VARCHAR(120) NOT NULL,
    effective_from DATE NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT pk_kpi_definition PRIMARY KEY (id),
    CONSTRAINT uq_kpi_definition_id_version UNIQUE (kpi_id, version),
    CONSTRAINT uq_kpi_definition_id_effective_from UNIQUE (kpi_id, effective_from),
    CONSTRAINT chk_kpi_definition_version_positive CHECK (version > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE INDEX idx_kpi_definition_lookup
    ON kpi_definition (kpi_id, effective_from);