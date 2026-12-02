class KPIDefinition:
    def __init__(
        self,
        kpi_id,
        version,
        name,
        formula,
        numerator_source,
        denominator_source,
        unit,
        higher_is_better,
        owner,
        effective_from
    ):
        self.kpi_id = kpi_id
        self.version = version
        self.name = name
        self.formula = formula
        self.numerator_source = numerator_source
        self.denominator_source = denominator_source
        self.unit = unit
        self.higher_is_better = higher_is_better
        self.owner = owner
        self.effective_from = effective_from