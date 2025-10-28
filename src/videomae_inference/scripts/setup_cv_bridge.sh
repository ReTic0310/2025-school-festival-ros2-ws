#!/bin/bash

# CV Bridge Setup Script for venv
# This script clones and sets up cv_bridge in the ROS2 workspace

# Don't exit on error - we'll handle errors manually
set +e

echo "===================================="
echo "CV Bridge Setup"
echo "===================================="

# Get workspace root (assuming this script is in src/videomae_inference/scripts/)
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
WS_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
SRC_DIR="$WS_ROOT/src"

echo "Workspace root: $WS_ROOT"
echo ""

# Define branch priority for ROS2 Jazzy
# Try in order: rolling (latest), iron (newest stable), humble (stable)
BRANCHES=("rolling" "iron" "humble")

# Function to clone with a specific branch
clone_vision_opencv() {
    local branch=$1
    echo "Attempting to clone vision_opencv with branch: $branch"

    cd "$SRC_DIR"
    if git clone https://github.com/ros-perception/vision_opencv.git -b "$branch" 2>/dev/null; then
        echo "✓ Successfully cloned vision_opencv (branch: $branch)"
        return 0
    else
        echo "✗ Failed to clone with branch: $branch"
        # Clean up failed attempt
        rm -rf "$SRC_DIR/vision_opencv" 2>/dev/null
        return 1
    fi
}

# Check if cv_bridge already exists in workspace
if [ -d "$SRC_DIR/vision_opencv" ]; then
    echo "vision_opencv already exists in workspace."
    echo ""
    read -p "Do you want to remove and re-clone it? (y/n) " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "Removing existing vision_opencv..."
        rm -rf "$SRC_DIR/vision_opencv"

        # Try to clone with different branches
        success=false
        for branch in "${BRANCHES[@]}"; do
            if clone_vision_opencv "$branch"; then
                success=true
                break
            fi
        done

        if [ "$success" = false ]; then
            echo ""
            echo "=========================================="
            echo "ERROR: Failed to clone vision_opencv"
            echo "=========================================="
            echo ""
            echo "All branch attempts failed. Please try one of these alternatives:"
            echo ""
            echo "Option 1: Install cv_bridge from apt (recommended for Jazzy)"
            echo "  sudo apt update"
            echo "  sudo apt install ros-jazzy-cv-bridge"
            echo ""
            echo "Option 2: Manual clone"
            echo "  cd $SRC_DIR"
            echo "  git clone https://github.com/ros-perception/vision_opencv.git -b rolling"
            echo ""
            exit 1
        fi
    else
        echo "Keeping existing vision_opencv."
    fi
else
    echo "vision_opencv not found in workspace."
    echo "Attempting to clone from GitHub..."
    echo ""

    # Try to clone with different branches
    success=false
    for branch in "${BRANCHES[@]}"; do
        if clone_vision_opencv "$branch"; then
            success=true
            break
        fi
    done

    if [ "$success" = false ]; then
        echo ""
        echo "=========================================="
        echo "ERROR: Failed to clone vision_opencv"
        echo "=========================================="
        echo ""
        echo "All branch attempts failed. Please try one of these alternatives:"
        echo ""
        echo "Option 1: Install cv_bridge from apt (recommended for Jazzy)"
        echo "  sudo apt update"
        echo "  sudo apt install ros-jazzy-cv-bridge"
        echo ""
        echo "Option 2: Manual clone with rolling branch"
        echo "  cd $SRC_DIR"
        echo "  git clone https://github.com/ros-perception/vision_opencv.git -b rolling"
        echo ""
        echo "Option 3: Check network connection and try again"
        echo "  ./scripts/setup_cv_bridge.sh"
        echo ""
        exit 1
    fi
fi

echo ""
echo "===================================="
echo "CV Bridge setup completed!"
echo "===================================="
echo ""
echo "Next steps:"
echo "1. Install system dependencies:"
echo "   sudo apt update"
echo "   sudo apt install libopencv-dev python3-opencv"
echo ""
echo "2. Build the workspace:"
echo "   cd $WS_ROOT"
echo "   colcon build --packages-select cv_bridge videomae_inference"
echo ""
echo "3. Source the workspace:"
echo "   rostao"
echo ""
