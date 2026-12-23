import pytest

from work_flow.domain.tool_config import Ruff, loosened_settings, read_mypy, read_ruff


def loosened(before: str, after: str, name: str = "pyproject.toml") -> list[str]:
    return [text for _, text in loosened_settings({name: before}, {name: after})]


STRICT = "[tool.mypy]\nstrict = true\n"


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        (STRICT, "[tool.mypy]\nstrict = false\n", ["mypy strict is off"]),
        (STRICT, "", ["mypy strict is off"]),
        (STRICT, STRICT + "warn_return_any = false\n", ["mypy warn_return_any is off"]),
        (STRICT, STRICT + "allow_untyped_defs = true\n", ["mypy disallow_untyped_defs is off"]),
        (STRICT, STRICT + "implicit_reexport = true\n", ["mypy disallow_implicit_reexport is off"]),
        (STRICT, STRICT + "no_implicit_reexport = false\n", ["mypy disallow_implicit_reexport is off"]),
        (STRICT, STRICT + "ignore_missing_imports = true\n", ["mypy report_missing_imports is off"]),
        (STRICT, STRICT + "ignore_errors = true\n", ["mypy report_errors is off"]),
        (STRICT, STRICT + "strict_optional = false\n", ["mypy strict_optional is off"]),
        (STRICT + "disallow_any_explicit = true\n", STRICT, ["mypy disallow_any_explicit is off"]),
        (STRICT, STRICT + 'disable_error_code = ["arg-type"]\n', ["mypy disable_error_code adds arg-type"]),
        (
            STRICT + 'enable_error_code = ["ignore-without-code"]\n',
            STRICT,
            ["mypy enable_error_code drops ignore-without-code"],
        ),
        (STRICT, STRICT + 'exclude = "legacy/"\n', ["mypy exclude adds legacy/"]),
        (STRICT + 'files = ["src", "tests"]\n', STRICT + 'files = ["src"]\n', ["mypy files drops tests"]),
        (STRICT, STRICT + 'follow_imports = "skip"\n', ["mypy follow_imports = skip"]),
    ],
)
def test_loosened_mypy_settings(before: str, after: str, expected: list[str]) -> None:
    assert loosened(before, after) == expected


@pytest.mark.parametrize(
    ("before", "after"),
    [
        (STRICT, STRICT + "disallow_any_explicit = true\n"),
        (STRICT, STRICT + "warn_return_any = true\n"),
        (STRICT, STRICT + 'plugins = ["pydantic.mypy"]\n'),
        (STRICT, STRICT + 'python_version = "3.14"\n'),
        ("[tool.mypy]\nstrict = false\n", "[tool.mypy]\nwarn_return_any = false\n"),
        ("", "[tool.mypy]\nignore_errors = true\n"),
        (STRICT + 'files = ["src", "tests"]\n', STRICT + 'files = ["."]\n'),
        (STRICT, STRICT + '[[tool.mypy.overrides]]\nmodule = "a"\ndisallow_any_expr = true\n'),
        (STRICT, STRICT.replace("true", "1")),  # mypy reads 1 as true
        ("[tool.mypy]\npretty = true\n", "[tool.mypy]\nwarn_return_any = false\n"),
        (STRICT + 'disable_error_code = ["a", "b"]\n', STRICT + 'disable_error_code = ["b"]\n'),
        (STRICT + 'enable_error_code = ["a"]\n', STRICT + 'enable_error_code = ["a", "b"]\n'),
        (STRICT + 'exclude = ["a", "b"]\n', STRICT + 'exclude = ["b"]\n'),
    ],
)
def test_tightened_or_neutral_mypy_settings(before: str, after: str) -> None:
    assert loosened(before, after) == []


def override(body: str, module: str = '"lib.*"') -> str:
    return f"{STRICT}[[tool.mypy.overrides]]\nmodule = {module}\n{body}\n"


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        (STRICT, override("ignore_missing_imports = true"), ["lib.*: report_missing_imports is off"]),
        (
            STRICT,
            override("ignore_errors = true", '["a", "b"]'),
            ["a: report_errors is off", "b: report_errors is off"],
        ),
        (STRICT, override('disable_error_code = ["misc"]'), ["lib.*: disable_error_code adds misc"]),
        (STRICT, override('follow_imports = "skip"'), ["lib.*: follow_imports = skip"]),
        (override("disallow_any_expr = true"), STRICT, ["lib.*: disallow_any_expr is off"]),
        (
            override("disallow_any_expr = true"),
            override("disallow_any_expr = false"),
            ["lib.*: disallow_any_expr is off"],
        ),
    ],
)
def test_loosened_overrides(before: str, after: str, expected: list[str]) -> None:
    assert loosened(before, after) == [f"mypy override for {text}" for text in expected]


def test_a_global_setting_is_not_repeated_for_every_override() -> None:
    before = override("warn_unreachable = true")

    assert loosened(before, before.replace("strict = true", "strict = false")) == ["mypy strict is off"]


def test_moving_mypy_settings_to_another_file_is_not_loosening() -> None:
    before = {"pyproject.toml": STRICT}

    assert list(loosened_settings(before, {"mypy.ini": "[mypy]\nstrict = True\n"})) == []


def test_a_new_file_that_takes_precedence_is_compared_with_the_old_settings() -> None:
    after = {"pyproject.toml": STRICT, "mypy.ini": "[mypy]\nwarn_unreachable = True\n"}

    assert list(loosened_settings({"pyproject.toml": STRICT}, after)) == [("mypy.ini", "mypy strict is off")]


def test_ini_sections_and_lists() -> None:
    before = "[mypy]\nstrict = True\nenable_error_code = a, b\n"
    after = "[mypy]\nstrict = yes\nenable_error_code = a\n[mypy-x.*,y]\nignore_errors = True\n[other]\nk = v\n"

    assert loosened(before, after, "setup.cfg") == [
        "mypy enable_error_code drops b",
        "mypy override for x.*: report_errors is off",
        "mypy override for y: report_errors is off",
    ]


def test_each_folder_is_compared_with_itself() -> None:
    before = {"pyproject.toml": STRICT, "sub/pyproject.toml": STRICT}

    assert list(loosened_settings(before, {"pyproject.toml": STRICT, "sub/pyproject.toml": "[tool.mypy]\n"})) == [
        ("sub/pyproject.toml", "mypy strict is off")
    ]


@pytest.mark.parametrize(("name", "text"), [("pyproject.toml", "["), ("setup.cfg", "x"), ("setup.cfg", "[other]\n")])
def test_unreadable_or_unrelated_files_hold_no_settings(name: str, text: str) -> None:
    assert read_mypy({name: text}) is None
    assert read_ruff({name: text}) is None


def ruff(body: str) -> str:
    return f"[tool.ruff.lint]\n{body}\n"


@pytest.mark.parametrize(
    ("before", "after", "expected"),
    [
        ('select = ["E", "ANN401"]', 'select = ["E"]', ["select drops ANN401"]),
        ('select = ["E"]', 'select = ["E1"]', ["select drops E"]),
        ('extend-select = ["B"]', "", ["select drops B"]),
        ('select = ["E"]', 'select = ["E"]\nignore = ["E501"]', ["ignore adds E501"]),
        ('select = ["ANN401"]', 'select = ["ANN401"]\nextend-ignore = ["ANN"]', ["ignore adds ANN"]),
        ('select = ["ALL"]', 'select = ["ALL"]\nignore = ["ALL"]', ["ignore adds ALL"]),
        ('select = ["E"]', 'select = ["E"]\nignore = ["ALL"]', ["ignore adds ALL"]),
        ('select = ["B"]\nextend-select = ["B"]', 'select = ["E"]', ["select drops B"]),
        (
            'select = ["S"]',
            'select = ["S"]\nper-file-ignores = { "a" = ["S1"] }\nextend-per-file-ignores = { "a" = ["S1"] }',
            ["per-file-ignores for a adds S1"],
        ),
        (
            'select = ["S"]',
            'select = ["S"]\nper-file-ignores = { "src/**" = ["S603"] }',
            ["per-file-ignores for src/** adds S603"],
        ),
        ('select = ["E"]', 'select = ["E"]\nexclude = ["old"]', ["exclude adds old"]),
        ("mccabe.max-complexity = 5", "mccabe.max-complexity = 9", ["mccabe.max-complexity raised from 5 to 9"]),
        (
            "flake8-tidy-imports.banned-api.\"typing.cast\".msg = 'x'",
            "flake8-tidy-imports.ban-relative-imports = 'all'",
            ["banned-api drops typing.cast"],
        ),
        (
            'select = ["E"]',
            'select = ["E"]\nflake8-annotations.allow-star-arg-any = true',
            ["allow-star-arg-any is on"],
        ),
    ],
)
def test_loosened_ruff_settings(before: str, after: str, expected: list[str]) -> None:
    assert loosened(ruff(before), ruff(after)) == [f"ruff {text}" for text in expected]


@pytest.mark.parametrize(
    ("before", "after"),
    [
        ('select = ["E1"]', 'select = ["E"]'),
        ('select = ["E"]', 'select = ["ALL"]'),
        ('select = ["E"]', 'select = ["E", "D"]\nignore = ["D203"]'),
        ('select = ["E"]\nignore = ["E5"]', 'select = ["E"]\nignore = ["E501"]'),
        ('select = ["E"]\nignore = ["E5"]', 'select = ["E"]\nper-file-ignores = { "a" = ["E501"] }'),
        ("mccabe.max-complexity = 5", "mccabe.max-complexity = 3"),
        ("mccabe.max-complexity = 5", 'select = ["E", "F"]'),
        ('select = ["E"]', 'select = ["E"]\nignore = ["AIR"]'),
        ('select = ["E"]\nper-file-ignores = { "a" = ["E5"] }', 'select = ["E"]\nper-file-ignores = { "a" = ["E5"] }'),
        (
            'select = ["E"]\nignore = ["E5"]\nper-file-ignores = { "a" = ["E5"] }',
            'select = ["E"]\nignore = ["E5"]\nper-file-ignores = { "a" = ["E5"] }',
        ),
        ("isort.lines-after-imports = 1", "isort.lines-after-imports = 2"),
        ('exclude = ["a", "b"]', 'exclude = ["b"]'),
        (
            "flake8-tidy-imports.banned-api.a.msg = 'x'",
            "flake8-tidy-imports.banned-api = { a.msg = 'x', b.msg = 'x' }",
        ),
    ],
)
def test_tightened_or_neutral_ruff_settings(before: str, after: str) -> None:
    assert loosened(ruff(before), ruff(after)) == []


def test_removing_the_ruff_settings_is_loosening() -> None:
    assert loosened(ruff('select = ["B"]'), "") == ["ruff select drops B"]


@pytest.mark.parametrize("name", ["ruff.toml", ".ruff.toml"])
def test_ruff_toml_and_the_old_place_for_lint_settings(name: str) -> None:
    assert loosened('select = ["B"]\n', 'select = ["F"]\n', name) == ["ruff select drops B"]


@pytest.mark.parametrize(
    ("name", "expected"),
    [("mypy.ini", "mypy strict is off"), (".mypy.ini", "mypy strict is off"), ("ruff.toml", "ruff select drops B")],
)
def test_an_empty_file_that_takes_over_drops_the_settings(name: str, expected: str) -> None:
    before = {"pyproject.toml": STRICT + ruff('select = ["F", "B"]')}

    assert (name, expected) in list(loosened_settings(before, before | {name: ""}))


def test_a_new_ruff_file_in_a_subfolder_is_compared_with_the_one_above() -> None:
    before = {"pyproject.toml": ruff('select = ["F", "B"]')}

    assert list(loosened_settings(before, before | {"src/ruff.toml": '[lint]\nselect = ["F"]\n'})) == [
        ("src/ruff.toml", "ruff select drops B")
    ]
    extending = 'extend = "../pyproject.toml"\nline-length = 99\n'
    assert list(loosened_settings(before, before | {"src/ruff.toml": extending})) == []
    assert list(loosened_settings(before | {"src/ruff.toml": extending}, before)) == []


@pytest.mark.parametrize("extended", ["ruff.toml", "../elsewhere.toml", "pyproject.toml"])
def test_an_extend_that_leads_nowhere_ends(extended: str) -> None:
    found = read_ruff({"ruff.toml": f'extend = "{extended}"\n', "pyproject.toml": ""})

    assert found is not None
    assert found.options["extend"] == extended


def test_extends_are_followed_to_the_end_and_the_nearest_file_wins() -> None:
    files = {
        "a/b/ruff.toml": 'extend = "../ruff.toml"\n[lint]\nignore = ["E1"]\n',
        "a/ruff.toml": 'extend = "../pyproject.toml"\nline-length = 90\n[lint]\nignore = ["E2"]\n',
        "pyproject.toml": "[tool.ruff]\nline-length = 80\npreview = true\n" + ruff('select = ["B"]'),
    }

    found = read_ruff(files, "a/b")

    assert found is not None
    assert found.options == {
        "extend": "../ruff.toml",
        "line-length": 90,
        "preview": True,
        "lint": {"select": ["B"], "ignore": ["E1", "E2"]},
    }


def test_a_lint_option_in_the_old_place_wins_over_the_extended_file() -> None:
    before = {"pyproject.toml": ruff('select = ["F", "B"]\nexclude = ["a"]')}
    nearer = 'extend = "../pyproject.toml"\nselect = ["F"]\nexclude = ["b"]\n'

    assert list(loosened_settings(before, before | {"src/ruff.toml": nearer})) == [
        ("src/ruff.toml", "ruff select drops B"),
        ("src/ruff.toml", "ruff exclude adds b"),
    ]
    assert read_ruff(before | {"src/ruff.toml": nearer}, "src") == Ruff(
        "src/ruff.toml",
        {
            "extend": "../pyproject.toml",
            "exclude": ["b"],
            "lint": {"select": ["F"], "exclude": ["a"]},
        },
    )


EXTENDED_RULES = 'select = ["F"]\nextend-select = ["B"]'
BANNED = 'flake8-tidy-imports.banned-api."typing.cast".msg = "x"'


@pytest.mark.parametrize(
    ("root", "nearer", "expected"),
    [
        # A nearer select starts the rules afresh, wherever either file writes it.
        (ruff(EXTENDED_RULES), '[lint]\nselect = ["F"]', ["ruff select drops B"]),
        (ruff(EXTENDED_RULES), 'select = ["F"]', ["ruff select drops B"]),
        (f"[tool.ruff]\n{EXTENDED_RULES}", '[lint]\nselect = ["F"]', ["ruff select drops B"]),
        (ruff('select = ["F", "B"]\nignore = ["B"]'), '[lint]\nselect = ["F", "B"]', []),
        # Without one, these lists add to the inherited ones.
        (ruff(EXTENDED_RULES), '[lint]\nextend-select = ["S"]', []),
        (ruff(EXTENDED_RULES), 'extend-select = ["S"]', []),
        (ruff(EXTENDED_RULES), '[lint]\nignore = ["B"]', ["ruff ignore adds B"]),
        ("[tool.ruff]\nextend-exclude = ['a']", 'extend-exclude = ["b"]', ["ruff exclude adds b"]),
        # Plugin settings are merged one by one, but a banned-api table replaces the inherited one.
        (ruff(BANNED), '[lint.flake8-tidy-imports]\nban-relative-imports = "all"', []),
        (ruff(BANNED), '[flake8-tidy-imports]\nban-relative-imports = "all"', []),
        (ruff(BANNED), "[lint.flake8-tidy-imports]\nbanned-api = {}", ["ruff banned-api drops typing.cast"]),
        (
            ruff("mccabe.max-complexity = 5"),
            "[mccabe]\nmax-complexity = 9",
            ["ruff mccabe.max-complexity raised from 5 to 9"],
        ),
    ],
)
def test_settings_are_merged_with_the_extended_file_as_ruff_does(root: str, nearer: str, expected: list[str]) -> None:
    before = {"pyproject.toml": root}
    after = before | {"src/ruff.toml": f'extend = "../pyproject.toml"\n{nearer}\n'}

    assert [text for _, text in loosened_settings(before, after)] == expected


@pytest.mark.parametrize(
    "plugin", ["flake8-annotations", "flake8-errmsg", "flake8-tidy-imports", "mccabe", "pycodestyle", "pylint"]
)
@pytest.mark.parametrize("table", ["", "lint."])
def test_each_plugin_is_read_in_both_places_and_merged_option_by_option(plugin: str, table: str) -> None:
    files = {
        "ruff.toml": f"[{table}{plugin}]\na = 1\nb = 1\n",
        "src/ruff.toml": f'extend = "../ruff.toml"\n[{table}{plugin}]\na = 2\n',
    }

    found = read_ruff(files, "src")

    assert found is not None
    assert found.options == {"extend": "../ruff.toml", "lint": {plugin: {"a": 2, "b": 1}}}


def test_the_lint_table_wins_over_the_old_place_in_one_file() -> None:
    found = read_ruff({"ruff.toml": 'select = ["B"]\n[lint]\nselect = ["F"]\n'})

    assert found == Ruff("ruff.toml", {"lint": {"select": ["F"]}})


def test_lists_and_file_ignores_of_the_extended_file_are_kept_or_replaced_as_ruff_does() -> None:
    root = """
extend-exclude = ["a"]
[lint]
extend-select = ["B"]
ignore = ["B1"]
extend-ignore = ["B2"]
per-file-ignores = { "a.py" = ["F1"] }
extend-per-file-ignores = { "a.py" = ["F1"], "c.py" = ["F3"] }
"""
    nearer = """
extend = "../ruff.toml"
extend-exclude = ["b"]
[lint]
extend-select = ["S"]
ignore = ["S1"]
extend-ignore = ["S2"]
per-file-ignores = { "b.py" = ["F2"] }
extend-per-file-ignores = { "a.py" = ["F2"], "b.py" = ["F2"] }
"""

    found = read_ruff({"ruff.toml": root, "src/ruff.toml": nearer}, "src")

    assert found is not None
    assert found.options == {
        "extend": "../ruff.toml",
        "extend-exclude": ["a", "b"],
        "lint": {
            "extend-select": ["B", "S"],
            "ignore": ["B1", "S1"],
            "extend-ignore": ["B2", "S2"],
            "per-file-ignores": {"b.py": ["F2"]},
            "extend-per-file-ignores": {"a.py": ["F1", "F2"], "b.py": ["F2"], "c.py": ["F3"]},
        },
    }


def test_a_select_in_the_middle_of_a_chain_hides_the_rules_beyond_it() -> None:
    files = {
        "a/b/ruff.toml": 'extend = "../ruff.toml"\n[lint]\nignore = ["E1"]\n',
        "a/ruff.toml": 'extend = "../ruff.toml"\nselect = ["E"]\n',
        "ruff.toml": '[lint]\nselect = ["F"]\nextend-select = ["B"]\nignore = ["E2"]\nextend-ignore = ["E3"]\n',
    }

    found = read_ruff(files, "a/b")

    assert found is not None
    assert found.options["lint"] == {"select": ["E"], "ignore": ["E1"]}


def test_ruff_files_that_extend_each_other_end() -> None:
    files = {"ruff.toml": 'extend = "a/ruff.toml"\n', "a/ruff.toml": 'extend = "../ruff.toml"\npreview = true\n'}

    found = read_ruff(files)

    assert found is not None
    assert found.options["preview"] is True


def test_the_same_exclude_in_two_places_counts() -> None:
    after = '[tool.ruff]\nexclude = ["a"]\nextend-exclude = ["a", "b"]\n' + ruff('exclude = ["b"]')

    assert loosened(ruff('select = ["F"]'), after + 'select = ["F"]\n') == [
        "ruff exclude adds a",
        "ruff exclude adds b",
    ]


def test_ruff_include_and_both_kinds_of_exclude_count() -> None:
    before = ruff('select = ["E"]\nexclude = ["a"]')

    assert loosened(before, f'[tool.ruff]\nexclude = ["src", ".claude"]\ninclude = ["x.py"]\n{before}') == [
        "ruff exclude adds src",
        "ruff include drops *.py",
        "ruff include drops *.pyi",
    ]


def test_a_wider_mypy_target_is_not_loosening() -> None:
    assert loosened(STRICT + 'files = ["src/a"]\n', STRICT + 'files = ["src"]\n') == []
