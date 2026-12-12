import json
from datetime import date, timedelta

import pytest
from hypothesis import given
from hypothesis import strategies as st

from work_flow.domain.memory import (
    EXPIRE_AFTER_DAYS,
    RECHECK_AFTER_DAYS,
    MemoryEntry,
    MemoryFormatError,
    Proposal,
    classify,
    parse_entries,
    parse_promote_hits,
)

TODAY = date(2026, 12, 12)


def entry(
    hits: int = 0, created_days_ago: int = 0, last_used_days_ago: int | None = None
) -> MemoryEntry:
    last_used = None if last_used_days_ago is None else TODAY - timedelta(last_used_days_ago)
    return MemoryEntry(
        id="m1",
        text="use uv",
        source="feedback",
        created=TODAY - timedelta(created_days_ago),
        last_used=last_used,
        hits=hits,
    )


def test_parse_entries() -> None:
    raw = json.dumps(
        [
            {
                "id": "a",
                "text": "t",
                "source": "s",
                "created": "2026-01-01",
                "last_used": "2026-02-01T10:00:00",
                "hits": 2,
            },
            {
                "id": "b",
                "text": "t",
                "source": "s",
                "created": "2026-01-01",
                "last_used": None,
                "hits": 0,
            },
        ]
    )

    assert parse_entries(raw) == [
        MemoryEntry("a", "t", "s", date(2026, 1, 1), date(2026, 2, 1), 2),
        MemoryEntry("b", "t", "s", date(2026, 1, 1), None, 0),
    ]


VALID = {"id": "a", "text": "t", "source": "s", "created": "2026-01-01", "last_used": None}


def bad(**fields: object) -> str:
    return json.dumps([{**VALID, "hits": 1, **fields}])


@pytest.mark.parametrize(
    ("raw", "reason"),
    [
        ("not json", "not valid JSON"),
        ('{"id": "a"}', "list"),
        ("[1]", "entry 0"),
        ('[{"id": "a"}]', "missing"),
        (bad(created="x"), "date"),
        (bad(hits="1"), "hits"),
        (bad(id=1), "id"),
    ],
)
def test_malformed_input_fails_with_the_reason(raw: str, reason: str) -> None:
    with pytest.raises(MemoryFormatError, match=reason):
        parse_entries(raw)


def test_promote_at_exactly_the_threshold() -> None:
    assert classify(entry(hits=3), TODAY, promote_hits=3) == Proposal.PROMOTE
    assert classify(entry(hits=2), TODAY, promote_hits=3) is None


def test_expire_when_unused_for_exactly_90_days() -> None:
    assert classify(entry(created_days_ago=200, last_used_days_ago=90), TODAY, 3) == Proposal.EXPIRE
    assert (
        classify(entry(created_days_ago=200, last_used_days_ago=89), TODAY, 3) == Proposal.RECHECK
    )


def test_never_used_counts_from_creation() -> None:
    assert classify(entry(created_days_ago=90), TODAY, 3) == Proposal.EXPIRE


def test_recheck_when_exactly_30_days_old() -> None:
    days_30 = entry(created_days_ago=30, last_used_days_ago=1)
    days_29 = entry(created_days_ago=29, last_used_days_ago=1)

    assert classify(days_30, TODAY, 3) == Proposal.RECHECK
    assert classify(days_29, TODAY, 3) is None


def test_promotion_wins_over_expiry() -> None:
    assert classify(entry(hits=5, created_days_ago=400), TODAY, 3) == Proposal.PROMOTE


def test_every_proposal_has_a_destination() -> None:
    assert all(proposal.destination for proposal in Proposal)


@given(
    st.integers(0, 10),
    st.integers(0, 400),
    st.one_of(st.none(), st.integers(0, 400)),
)
def test_classification_follows_the_thresholds(
    hits: int, created: int, last_used: int | None
) -> None:
    proposal = classify(entry(hits, created, last_used), TODAY, promote_hits=3)
    idle = created if last_used is None else last_used

    if hits >= 3:
        assert proposal is Proposal.PROMOTE
    elif idle >= EXPIRE_AFTER_DAYS:
        assert proposal is Proposal.EXPIRE
    elif created >= RECHECK_AFTER_DAYS:
        assert proposal is Proposal.RECHECK
    else:
        assert proposal is None


def test_parse_promote_hits() -> None:
    assert parse_promote_hits(None) == (3, None)
    assert parse_promote_hits("5") == (5, None)
    hits, warning = parse_promote_hits("many")
    assert hits == 3
    assert warning is not None
