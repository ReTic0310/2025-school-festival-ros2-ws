#!/usr/bin/env bash

# Setup ROS2 environment
source /home/ifl_admin/envscript/ros_tao_ws.sh

# Launch VideoMAE viewer node only
# This will display the camera feed with classification overlay
# Press 'q' in the window to quit
ros2 run videomae_inference videomae_viewer_node
