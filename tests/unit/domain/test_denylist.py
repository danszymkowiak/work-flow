from hypothesis import given
from hypothesis import strategies as st

from work_flow.domain.denylist import Match, find_matches, parse_denylist

ascii_words = st.text(alphabet="abcdefghijklmnopqrstuvwxyz", min_size=1)


def test_parse_skips_blank_and_comment_lines() -> None:
    text = "acme\n\n  # a comment\n  Desk Alpha  \n#another\n"

    assert parse_denylist(text) == ("acme", "Desk Alpha")


def test_parse_empty_text_gives_no_terms() -> None:
    assert parse_denylist("") == ()


def test_match_is_case_insensitive_with_line_number() -> None:
    text = "first line\nwe use ACME tables\nlast"

    assert find_matches("a.py", text, ("acme",)) == [Match("a.py", 2, "acme")]


def test_no_match_gives_empty_list() -> None:
    assert find_matches("a.py", "nothing here", ("acme",)) == []


def test_several_terms_on_several_lines_are_all_reported() -> None:
    text = "acme and beta\nbeta again"

    assert find_matches("f", text, ("acme", "beta")) == [
        Match("f", 1, "acme"),
        Match("f", 1, "beta"),
        Match("f", 2, "beta"),
    ]


def test_no_terms_never_match() -> None:
    assert find_matches("f", "anything", ()) == []


@given(st.text(), ascii_words, st.text())
def test_a_term_inserted_anywhere_is_found_in_any_case(before: str, term: str, after: str) -> None:
    text = before + term.upper() + after

    assert term in {m.term for m in find_matches("f", text, (term,))}


@given(st.text(alphabet="0123456789 \n"), ascii_words)
def test_text_without_the_term_never_matches(text: str, term: str) -> None:
    assert find_matches("f", text, (term,)) == []
