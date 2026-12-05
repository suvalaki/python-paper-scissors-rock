"""Measure application import and command-schema construction in a fresh process."""

from policy_training.cli import main

raise SystemExit(main(["--help"]))
