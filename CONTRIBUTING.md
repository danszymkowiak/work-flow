# Contributing

## Sign-off
By contributing, you certify the Developer Certificate of Origin 1.1
(https://developercertificate.org). Sign off each commit with
`git commit -s`, which adds:

    Signed-off-by: Your Name <you@example.com>

Contributions are licensed under the license of the part of the
repo they modify (Apache-2.0 for code, CC-BY-4.0 for docs).

## Code
The rules are in ADRs [0016](docs/decisions/0016-layer-names-workflows-io-wiring.md) (architecture),
[0026](docs/decisions/0026-python-tooling-checked-typing-standards.md) (tooling and tests),
[0011](docs/decisions/0011-continuous-integration-runtime-job.md) (CI) and [0012](docs/decisions/0012-runtime-packaging-and-hook-launcher.md) (runtime packaging). In short:

- **Setup.** Install [uv](https://docs.astral.sh/uv/), make and the Claude Code CLI, then run `make setup` once
  after cloning. It installs the dependencies and the pre-commit hooks.
- **Layers.** `domain` is pure: no I/O, no clock, no randomness; times and IDs are passed in.
  `workflows` holds use cases and the ports (`typing.Protocol`) they need. `io` implements
  ports, `entrypoints` call workflows, and `wiring` puts them together. A layer
  never imports one above it; import-linter enforces this.
- **Test first.** For `domain` and `workflows`, write a failing test before the code, and use
  Hypothesis for properties of the core. Coverage of both must stay at 100% (branches).
  Adapters get integration tests, marked `@pytest.mark.integration`.
- **Fast tests.** pytest runs in random order (pytest-randomly; repeat an order with
  `--randomly-seed=N`), without xdist except for `make test-integration`, where it measured faster. A unit test that
  takes over 3 seconds fails locally (`tests/timing.py`; not in CI): make it faster rather than
  raising the limit. The `ci` Hypothesis profile (`HYPOTHESIS_PROFILE=ci`) is for CI only; run
  locally, its larger budgets can trip the limit.
- **Tests in git hooks.** Every commit runs the unit tests it affects
  (`make test-affected`, pytest-testmon; the first run has no data and runs them all), and a
  push runs the full unit suite with the coverage gate (`make test-unit`). Clones set up
  before the pre-push hook existed need `make setup` again.
- **Vendored copy.** The plugin runs `plugins/work-flow/lib/work_flow`, a copy of `src/work_flow`.
  After changing `src/`, run `make vendor`; `make check` fails until the copy matches. Runtime
  code must work on Python 3.13 and needs only the standard library.
- **Run `make check` before opening a pull request.** CI runs the same Makefile targets.
- **Dead code.** If vulture flags a name that is used implicitly, add it to
  `vulture_whitelist.py` with a comment saying who uses it.

## Decisions
Significant decisions are recorded as ADRs in [`docs/decisions/`](docs/decisions/README.md).
Accepted ADRs are superseded by new ones, never rewritten.
