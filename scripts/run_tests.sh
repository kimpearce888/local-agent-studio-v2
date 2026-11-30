#!/bin/bash
# Run the full test suite for this repository from anywhere:
#   bash /home/z/my-project/local-agent-studio-v2/scripts/run_tests.sh [pattern]
# The optional pattern is a discovery glob, e.g. 'test_build.py'.
set -e
cd "$(dirname "$0")/.."
export PYTHONPATH="$(pwd)"
if [ -n "$1" ]; then
    python3 -m unittest discover -s tests -p "$1"
else
    python3 -m unittest discover -s tests
fi
