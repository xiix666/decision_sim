#!/bin/bash
# Setup script: install all dependencies and build all packages
# Run once after cloning the project

set -e
echo "========================================"
echo " Sentry Simulator — Environment Setup"
echo "========================================"

# 1. Install system Python 3.10 packages
echo ""
echo "[1/4] Installing Python 3.10 packages..."
/usr/bin/python3.10 -m pip install --user PyQt6 matplotlib PyYAML Pillow numpy 2>&1 | tail -3

# 2. Install catkin_pkg + empy for ROS2 build
/usr/bin/python3.10 -m pip install --user catkin_pkg "empy==3.3.4" lark-parser 2>&1 | tail -3

# 3. Install ROS2 python deps
/usr/bin/python3.10 -m pip install --user ament_index_python 2>&1 | tail -3

# 4. Source ROS2
echo ""
echo "[2/4] Sourcing ROS2..."
source /opt/ros/humble/setup.bash 2>/dev/null || source /opt/ros/jazzy/setup.bash 2>/dev/null || {
    echo "WARNING: Could not find ROS2 setup.bash. Please source it manually."
}

# 5. Build the interface and simulator packages
echo ""
echo "[3/4] Building rm_interfaces..."
export PATH="/usr/bin:$PATH"
rm -rf build/rm_interfaces install/rm_interfaces \
       build/sentry_simulator install/sentry_simulator

echo ""
echo "[4/4] Building rm_interfaces + sentry_simulator..."
colcon build --packages-select rm_interfaces sentry_simulator --symlink-install

echo ""
echo "Done!"
echo ""
echo "========================================"
echo " Launch:"
echo "   bash run_simulator.sh"
echo "========================================"
