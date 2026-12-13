# Fixtures for `semgrep --test`: each rule has lines it must flag (ruleid) and must not (ok).
import json
import tomllib
from unittest import mock
from unittest.mock import patch

import yaml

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


def hooks_of(raw):
    document = json.loads(raw)
    # ruleid: work-flow-config-get-default
    return document.get("hooks", {})


def project_of(path):
    with open(path, "rb") as file:
        data = tomllib.load(file)
    # ruleid: work-flow-config-get-default
    return data["tool"].get("ruff", {})


def lookup_of(path):
    with open(path) as file:
        loaded = yaml.safe_load(file)
    tables = loaded["tables"]
    # ruleid: work-flow-config-get-default
    return tables.get("prices", "daily")


def hooks_from_file(path):
    with open(path) as file:
        document = json.load(file)
    # ruleid: work-flow-config-get-default
    return document.get("hooks", {})


def ruff_line_length(path):
    with open(path, "rb") as file:
        # ruleid: work-flow-config-get-default
        return tomllib.load(file)["tool"]["ruff"].get("line-length", 88)


def ruff_section(path):
    with open(path, "rb") as file:
        ruff = tomllib.load(file)["tool"]["ruff"]
    # ruleid: work-flow-config-get-default
    return ruff.get("line-length", 88)


def merged_window(config, overrides):
    merged = {**config["windows"], **overrides}
    # ok: work-flow-config-get-default
    return merged.get("return_window", 1)


def lint_select(raw):
    # ruleid: work-flow-config-get-default
    return json.loads(raw)["tool"]["ruff"]["lint"].get("select", [])


def lint_ignore(raw):
    document = json.loads(raw)
    tool = document["tool"]
    ruff = tool["ruff"]
    lint = ruff["lint"]
    # A limit: split across variables, the chain is followed through two subscripts only.
    # ok: work-flow-config-get-default
    return lint.get("ignore", [])


def counted(words):
    counts = {}
    for word in words:
        # ok: work-flow-config-get-default
        counts[word] = counts.get(word, 0) + 1
    return counts


def document_strict(raw):
    document = json.loads(raw)
    # ok: work-flow-config-get-default
    return document["hooks"]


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
