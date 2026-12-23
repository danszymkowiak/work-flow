"""Print a Python package's import graph, or one module's place in it.

  uv run --no-project --with grimp python graph.py <package>
  uv run --no-project --with grimp python graph.py <package> <module>...

Run it from the directory that holds the package or its src/. It reads
the source and never imports it.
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
    root = graph.find_modules_directly_imported_by(package)
    if root:
        tops = {".".join(m.split(".")[:depth]) for m in root}
        lines.append(f"{package} (its __init__) -> {names(tops)}")
    for child in sorted(graph.find_children(package)):
        imports, _ = neighbours(graph, child)
        tops = {".".join(m.split(".")[:depth]) for m in imports}
        lines.append(f"{child} -> {names(tops)}")
    return lines


def detail(graph: grimp.ImportGraph, package: str, module: str) -> list[str]:
    """Describe one module: its imports, its importers and everything downstream of it."""
    imports, importers = neighbours(graph, module)
    affected = graph.find_downstream_modules(module, as_package=True)
    return [
        f"{module} (inside {package} only)",
        f"  imports: {names(imports)}",
        f"  imported by: {names(importers)}",
        f"  affected by a change: {names(affected)}",
    ]


def build(package: str) -> grimp.ImportGraph:
    """Build the graph from ./src or the current directory, without running project code."""
    roots = [Path.cwd() / "src", Path.cwd()]
    parts = package.split(".")
    for depth in range(1, len(parts)):  # grimp would import a regular parent package to find the child
        if any(root.joinpath(*parts[:depth], "__init__.py").exists() for root in roots):
            parent = ".".join(parts[:depth])
            sys.exit(f"{package} is a subpackage: pass {parent} as the package and {package} as a module")
    if not any(root.joinpath(*parts).is_dir() for root in roots):
        sys.exit(f"no package {package} in {roots[0]} or {roots[1]}")
    sys.path[:0] = [str(root) for root in roots]
    return grimp.build_graph(package, cache_dir=None)  # no .grimp_cache in the repository


def main() -> None:
    """Parse the arguments and print the graph."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("package", help="the top-level package, as imported")
    parser.add_argument("modules", nargs="*", help="dotted modules or subpackages to look at")
    args = parser.parse_args()

    graph = build(args.package)
    missing = [m for m in args.modules if m not in graph.modules]
    if missing:
        sys.exit(f"no module {', '.join(missing)} in {args.package}")
    lines = [line for m in args.modules for line in detail(graph, args.package, m)] or overview(graph, args.package)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
