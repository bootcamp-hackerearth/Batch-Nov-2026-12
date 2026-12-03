import pytest
from datetime import date, timedelta, datetime
from zoneinfo import ZoneInfo

from pipeline.validate import (get_previous_business_date, validate_business_date, is_feed_complete)
from pipeline.exceptions import FutureDateError
from config import TIMEZONE


def test_get_previous_business_date():
    expected = datetime.now(ZoneInfo(TIMEZONE)).date() - timedelta(days=1)

    assert get_previous_business_date() == expected


def test_validate_business_date_valid(previous_business_date):
    assert validate_business_date(previous_business_date) is None


@pytest.mark.parametrize(
    "input_date",
    [
        date.today(),
        date.today() + timedelta(days=1),
        date.today() + timedelta(days=10)
    ]
)
def test_validate_business_date_invalid(input_date):
    with pytest.raises(FutureDateError):
        validate_business_date(input_date)


@pytest.mark.parametrize(
    "data, required_fields, expected",
    [
        ({"net_sales": 10000}, ["net_sales"], True),
        ({"net_sales": None}, ["net_sales"], False),
        ({}, ["net_sales"], False),
        ({"net_sales": 10000}, ["net_sales", "transactions"], False),
        ({}, [], True),
        (None, ["net_sales"], False)
    ]
)
def test_is_feed_complete(data, required_fields, expected):
    assert is_feed_complete(data, required_fields) == expected
