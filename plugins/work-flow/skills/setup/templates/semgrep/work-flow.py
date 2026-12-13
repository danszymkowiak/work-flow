# Fixtures for `semgrep --test`: each rule has lines it must flag (ruleid) and must not (ok).
from unittest import mock
from unittest.mock import patch

from prices import load


def fill(frame):
    # ruleid: work-flow-silent-fillna
    return frame.fillna(0)


def keep_missing(frame):
    # ok: work-flow-silent-fillna
    return frame.isna()


def read_bare(path):
    # ruleid: work-flow-swallowed-exception
    try:
        return open(path).read()
    except Exception:
        return None


def read_passing(path):
    # ruleid: work-flow-swallowed-exception
    try:
        open(path).read()
    except Exception as error:
        pass


def read_specific(path):
    # ok: work-flow-swallowed-exception
    try:
        return open(path).read()
    except FileNotFoundError as error:
        raise ValueError(f"no prices at {path}") from error


def read_and_reraise(path, log):
    # ok: work-flow-swallowed-exception
    try:
        return open(path).read()
    except Exception:
        log.exception("reading %s", path)
        raise


def window(settings):
    # ruleid: work-flow-config-get-default
    return settings.get("return_window", 1)


def cached(cache, key):
    # ok: work-flow-config-get-default
    return cache.get(key, None)


def window_strict(config):
    # ok: work-flow-config-get-default
    return config["return_window"]


def test_daily_returns_mocked(prices):
    # ruleid: work-flow-mock-unit-under-test
    with mock.patch.object(load, "daily_returns", return_value=[0.0]):
        result = load.daily_returns(prices)
    assert result == [0.0]


def test_daily_returns_with_patch(prices):
    # ruleid: work-flow-mock-unit-under-test
    with patch.object(load, "daily_returns", return_value=[0.0]):
        load.daily_returns(prices)


def test_daily_returns_with_fake_reader(prices):
    # ok: work-flow-mock-unit-under-test
    with mock.patch.object(load, "read_csv", return_value=prices):
        result = load.daily_returns(prices)
    assert len(result) == len(prices)


def test_daily_returns_mocked_in_assert(prices):
    # ruleid: work-flow-mock-unit-under-test
    with patch.object(load, "daily_returns", return_value=[0.0]):
        assert load.daily_returns(prices) == [0.0]


def test_daily_returns_mocked_in_nested_assert(prices):
    # ruleid: work-flow-mock-unit-under-test
    with mock.patch.object(load, "daily_returns", return_value=[0.0]):
        assert len(load.daily_returns(prices)) == 1


def test_daily_returns_real_after_patch(prices):
    # ok: work-flow-mock-unit-under-test
    with patch.object(load, "daily_returns", return_value=[0.0]):
        pass
    assert load.daily_returns(prices) == []


def test_daily_returns_other_call_in_assert(prices):
    # ok: work-flow-mock-unit-under-test
    with patch.object(load, "read_csv", return_value=prices):
        assert load.daily_returns(prices) == []


def test_daily_returns_mocked_under_if(prices):
    # ruleid: work-flow-mock-unit-under-test
    with patch.object(load, "daily_returns", return_value=[0.0]):
        if prices:
            assert load.daily_returns(prices) == [0.0]


def test_daily_returns_mocked_under_for(prices):
    # ruleid: work-flow-mock-unit-under-test
    with patch.object(load, "daily_returns", return_value=[0.0]):
        for price in prices:
            load.daily_returns([price])


def test_daily_returns_mocked_in_nested_with(prices):
    # ruleid: work-flow-mock-unit-under-test
    with patch.object(load, "daily_returns", return_value=[0.0]):
        with open("prices.csv") as handle:
            load.daily_returns(handle)


def test_daily_returns_mocked_as_fake(prices):
    # ruleid: work-flow-mock-unit-under-test
    with patch.object(load, "daily_returns", return_value=[0.0]) as fake:
        assert load.daily_returns(prices) == fake.return_value


def test_daily_returns_mocked_with_other_manager(prices):
    # ruleid: work-flow-mock-unit-under-test
    with patch.object(load, "daily_returns", return_value=[0.0]), open("prices.csv"):
        assert load.daily_returns(prices) == [0.0]


def test_fake_daily_returns_only(prices):
    # ok: work-flow-mock-unit-under-test
    with patch.object(load, "daily_returns", return_value=[0.0]) as fake:
        fake.assert_called_once()
