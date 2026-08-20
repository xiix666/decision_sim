#!/bin/bash
# Build the simulator and its message interfaces with Python 3.10
# Ensures the system Python is used instead of conda's Python 3.13

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Force system Python 3.10 over conda's Python 3.13
export PATH="/usr/bin:$PATH"

echo "========================================"
echo " Building rm_interfaces + sentry_simulator"
echo " Using: $(python3 --version) ($(which python3))"
echo "========================================"

# Clean and rebuild
rm -rf build/rm_interfaces install/rm_interfaces \
       build/sentry_simulator install/sentry_simulator

colcon build --packages-select rm_interfaces sentry_simulator --symlink-install

echo ""
echo "========================================"
echo " Build complete."
echo "   bash run_simulator.sh"
echo "========================================"
