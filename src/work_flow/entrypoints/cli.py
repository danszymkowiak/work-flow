"""Command-line interface."""

import argparse


def run(argv: list[str], version: str) -> int:
    """Parse arguments and run the command; return the exit code."""
    parser = argparse.ArgumentParser(prog="work-flow")
    parser.add_argument("--version", action="version", version=f"%(prog)s {version}")
    parser.parse_args(argv)
    return 0
