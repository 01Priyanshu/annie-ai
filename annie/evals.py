"""Run command evaluations with tools stubbed, without real laptop actions."""
import logging
import sys

from sanae.evals import run

if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    run(sys.argv[1:] or None)
