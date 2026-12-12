"""Run work-flow from the plugin folder with nothing installed: ``python work-flow.py <command>``.

The package is vendored in ``../lib`` (``make vendor``); it needs only the standard library.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "lib"))

from work_flow import bootstrap  # the path must be set first

bootstrap.main()
