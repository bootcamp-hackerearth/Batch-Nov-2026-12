
import pytest

from pipeline.completeness import set_completeness_flag
from pipeline.load import create_store_validator
from models.store import StoreMaster
from datetime import date


def test_all_fields_complete():
    raw_data = {
        "net_sales": 50000,
        "transactions": 200,
        "footfall": 600
    }

    result = set_completeness_flag(raw_data)

    assert result == {
        "net_sales": True,
        "transactions": True,
        "footfall": True
    }


def test_missing_field():
    raw_data = {
        "net_sales": 50000,
        "transactions": None,
        "footfall": 600
    }

    result = set_completeness_flag(raw_data)

    assert result["net_sales"] is True
    assert result["transactions"] is False
    assert result["footfall"] is True








