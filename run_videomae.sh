#!/usr/bin/env bash

# Setup ROS2 environment
source /home/ifl_admin/envscript/ros_tao_ws.sh

# Launch VideoMAE inference node (model_path is now set in the launch file)
ros2 launch videomae_inference videomae_inference.launch.py
