import pytest

from work_flow.domain.tool_config import loosened_settings, read_mypy, read_ruff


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
    ],
)
def test_tightened_or_neutral_ruff_settings(before: str, after: str) -> None:
    assert loosened(ruff(before), ruff(after)) == []


def test_removing_the_ruff_settings_is_loosening() -> None:
    assert loosened(ruff('select = ["B"]'), "") == ["ruff select drops B"]


def test_ruff_toml_and_the_old_place_for_lint_settings() -> None:
    assert loosened('select = ["B"]\n', 'select = ["F"]\n', "ruff.toml") == ["ruff select drops B"]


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


def test_ruff_include_and_both_kinds_of_exclude_count() -> None:
    before = ruff('select = ["E"]\nexclude = ["a"]')

    assert loosened(before, f'[tool.ruff]\nexclude = ["src", ".claude"]\ninclude = ["x.py"]\n{before}') == [
        "ruff exclude adds src",
        "ruff include drops *.py",
        "ruff include drops *.pyi",
    ]


def test_a_wider_mypy_target_is_not_loosening() -> None:
    assert loosened(STRICT + 'files = ["src/a"]\n', STRICT + 'files = ["src"]\n') == []
