
import pytest

from metrics.status import _determine_status


# T-03 and T-04: Status determination

@pytest.mark.parametrize(
    "value, target, higher_is_better, expected",
    [
        (97, 100, True, "watch"),
        (13.2, 12, False, "watch"),
    ]
)
def test_determine_status(value, target, higher_is_better, expected):

    result = _determine_status(
        value,
        target,
        higher_is_better
    )

    assert result == expected


# Additional boundary tests

@pytest.mark.parametrize(
    "value, target, higher_is_better, expected",
    [
        (100, 100, True, "on_track"),
        (98, 100, True, "on_track"),
        (89, 100, True, "off_track"),
        (8, 8, False, "on_track"),
        (8.9, 8, False, "off_track"),
    ]
)
def test_status_boundaries(value, target, higher_is_better, expected):

    assert _determine_status(
        value, target, higher_is_better
    ) == expected


# Invalid targets

@pytest.mark.parametrize("target", [0, -10])
def test_invalid_target(target):

    with pytest.raises(ValueError):
        _determine_status(100, target, True)
