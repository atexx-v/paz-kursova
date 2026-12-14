#!/bin/bash
DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$DIR/src/paz_nav"
python3 -m pytest test -q --cov=paz_nav.core --cov-report=term-missing
