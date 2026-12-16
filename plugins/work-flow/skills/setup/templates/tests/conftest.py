import os

from hypothesis import settings

# A unit test slower than 3 seconds fails locally, not in CI (tests/timing.py): make it faster.
pytest_plugins = ["tests.timing"]

settings.register_profile("ci", max_examples=1000, derandomize=True, deadline=None)
settings.register_profile("dev", max_examples=100)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "dev"))
