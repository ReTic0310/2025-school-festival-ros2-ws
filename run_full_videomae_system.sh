#!/usr/bin/env bash

# Setup ROS2 environment
source /home/ifl_admin/envscript/ros_tao_ws.sh

echo "Starting full VideoMAE system..."
echo "Components:"
echo "  - USB Camera Node (auto-detect eMeet camera)"
echo "  - VideoMAE Inference Node"
echo "  - VideoMAE Viewer Node (visualization)"
echo ""
echo "Press 'q' in the viewer window to quit"
echo ""

# Launch all components together using launch file
# Then start the viewer in foreground
ros2 launch videomae_inference videomae_with_camera.launch.py &

# Wait a bit for the launch to start
sleep 3

# Run the viewer node
ros2 run videomae_inference videomae_viewer_node
