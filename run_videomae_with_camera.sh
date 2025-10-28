#!/usr/bin/env bash

# Setup ROS2 environment
source /home/ifl_admin/envscript/ros_tao_ws.sh

# Launch USB camera + VideoMAE inference node together
# This will auto-detect the eMeet camera and start both nodes
ros2 launch videomae_inference videomae_with_camera.launch.py
