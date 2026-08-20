#!/bin/bash
# Launch script for sentry_simulator
# Uses Python 3.10 (required by ROS2 Humble) for compatibility

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
WORKSPACE_DIR="$SCRIPT_DIR"

source "$WORKSPACE_DIR/install/setup.bash"
exec /usr/bin/python3.10 -m sentry_simulator.main "$@"
