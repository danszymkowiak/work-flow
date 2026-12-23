"""Print a Python package's import graph, or one module's place in it.

  uv run --no-project --with grimp python graph.py <package>
  uv run --no-project --with grimp python graph.py <package> <module>...

Run it from the repository root. It reads the source (src/ or flat layout) and never imports it.
"""

import argparse
import sys
from pathlib import Path

import grimp


def names(modules: set[str]) -> str:
    """Join module names, sorted, or say there are none."""
    return ", ".join(sorted(modules)) or "none"


def neighbours(graph: grimp.ImportGraph, module: str) -> tuple[set[str], set[str]]:
    """Return what the module, with its submodules, imports and what imports it."""
    inside = {module} | graph.find_descendants(module)
    imports = set[str]().union(*(graph.find_modules_directly_imported_by(m) for m in inside))
    importers = set[str]().union(*(graph.find_modules_that_directly_import(m) for m in inside))
    return imports - inside, importers - inside


def overview(graph: grimp.ImportGraph, package: str) -> list[str]:
    """One line per top-level module: the top-level modules it imports."""
    depth = package.count(".") + 2
    lines: list[str] = []
    for child in sorted(graph.find_children(package)):
        imports, _ = neighbours(graph, child)
        tops = {".".join(m.split(".")[:depth]) for m in imports}
        lines.append(f"{child} -> {names(tops)}")
    return lines


def detail(graph: grimp.ImportGraph, module: str) -> list[str]:
    """Describe one module: its imports, its importers and everything downstream of it."""
    imports, importers = neighbours(graph, module)
    affected = graph.find_downstream_modules(module, as_package=True)
    return [
        module,
        f"  imports: {names(imports)}",
        f"  imported by: {names(importers)}",
        f"  affected by a change: {names(affected)}",
    ]


def main() -> None:
    """Parse the arguments and print the graph."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("package", help="the top-level package, as imported")
    parser.add_argument("modules", nargs="*", help="dotted modules or subpackages to look at")
    args = parser.parse_args()

    sys.path[:0] = [str(Path.cwd() / "src"), str(Path.cwd())]
    graph = grimp.build_graph(args.package, cache_dir=None)  # no .grimp_cache in the repository
    missing = [m for m in args.modules if m not in graph.modules]
    if missing:
        sys.exit(f"no module {', '.join(missing)} in {args.package}")
    lines = [line for m in args.modules for line in detail(graph, m)] or overview(graph, args.package)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
