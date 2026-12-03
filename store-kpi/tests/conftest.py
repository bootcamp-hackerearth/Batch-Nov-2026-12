import pytest
from datetime import date, timedelta

@pytest.fixture
def previous_business_date():
    return date.today() - timedelta(days=1)