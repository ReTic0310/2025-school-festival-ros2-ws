#!/bin/bash

# VideoMAE Inference Package Setup Script
# This script installs required Python packages in the venv

# Don't exit on error for cv_bridge setup
set +e

echo "===================================="
echo "VideoMAE Inference Setup"
echo "===================================="

# Get the directory where this script is located
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
PACKAGE_DIR="$(dirname "$SCRIPT_DIR")"
WS_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"

# Check if virtual environment is activated
if [[ -z "${VIRTUAL_ENV}" ]]; then
    echo "Error: Virtual environment is not activated!"
    echo "Please run 'rostao' command to activate the virtual environment first."
    exit 1
fi

echo "Virtual environment detected: $VIRTUAL_ENV"
echo ""

# Check for cv_bridge
echo "Checking cv_bridge..."
if [ -d "$WS_ROOT/src/vision_opencv" ]; then
    echo "✓ cv_bridge found in workspace"
    CV_BRIDGE_STATUS="workspace"
else
    # Check if cv_bridge is installed via apt
    if dpkg -l | grep -q "ros-jazzy-cv-bridge"; then
        echo "✓ cv_bridge installed via apt"
        CV_BRIDGE_STATUS="apt"
    else
        echo "✗ cv_bridge not found in workspace or system"
        echo ""
        echo "cv_bridge is required for this package to work."
        echo "Please choose how to install it:"
        echo ""
        echo "  1) Clone from Git (venv環境で完結、推奨)"
        echo "  2) Install from apt (簡単、システム全体)"
        echo "  3) Skip for now (後でインストール)"
        echo ""
        read -p "Your choice (1/2/3): " -n 1 -r
        echo
        echo ""

        case $REPLY in
            1)
                echo "Attempting to clone cv_bridge from Git..."
                bash "$SCRIPT_DIR/setup_cv_bridge.sh"

                # Check if clone was successful
                if [ $? -eq 0 ] && [ -d "$WS_ROOT/src/vision_opencv" ]; then
                    echo "✓ cv_bridge successfully cloned"
                    CV_BRIDGE_STATUS="workspace"
                else
                    echo ""
                    echo "⚠ Warning: cv_bridge clone failed or was cancelled"
                    echo "You can try installing from apt instead:"
                    echo "  sudo apt update && sudo apt install ros-jazzy-cv-bridge"
                    echo ""
                    read -p "Continue setup without cv_bridge? (y/n) " -n 1 -r
                    echo
                    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
                        echo "Setup cancelled."
                        exit 1
                    fi
                    CV_BRIDGE_STATUS="none"
                fi
                ;;
            2)
                echo "Installing cv_bridge from apt..."
                echo "Please run the following command:"
                echo "  sudo apt update && sudo apt install ros-jazzy-cv-bridge"
                echo ""
                read -p "Press Enter after installing cv_bridge via apt, or Ctrl+C to cancel..."

                if dpkg -l | grep -q "ros-jazzy-cv-bridge"; then
                    echo "✓ cv_bridge successfully installed via apt"
                    CV_BRIDGE_STATUS="apt"
                else
                    echo "⚠ Warning: cv_bridge not detected. Please install it manually."
                    CV_BRIDGE_STATUS="none"
                fi
                ;;
            3)
                echo "Skipping cv_bridge setup."
                echo "Note: You MUST install cv_bridge before running the node."
                echo "  Git: ./scripts/setup_cv_bridge.sh"
                echo "  apt: sudo apt install ros-jazzy-cv-bridge"
                CV_BRIDGE_STATUS="none"
                ;;
            *)
                echo "Invalid choice. Skipping cv_bridge setup."
                CV_BRIDGE_STATUS="none"
                ;;
        esac
    fi
fi

echo ""

# Exit on error for the rest of the script
set -e

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install requirements
echo ""
echo "Installing Python dependencies..."
pip install -r "$PACKAGE_DIR/requirements.txt"

echo ""
echo "===================================="
echo "Setup completed successfully!"
echo "===================================="
echo ""
echo "Next steps:"
echo "1. Install system dependencies if not done yet:"
echo "   sudo apt update"
echo "   sudo apt install libopencv-dev python3-opencv"
echo ""
echo "2. Make sure your VideoMAE model is ready"
echo ""
echo "3. Build the ROS2 workspace:"
echo "   cd $WS_ROOT"

# Show appropriate build command based on cv_bridge status
if [ "$CV_BRIDGE_STATUS" = "workspace" ]; then
    echo "   colcon build --packages-select cv_bridge videomae_inference"
    echo ""
    echo "   Note: cv_bridge will be built from source (this may take a few minutes)"
elif [ "$CV_BRIDGE_STATUS" = "apt" ]; then
    echo "   colcon build --packages-select videomae_inference"
    echo ""
    echo "   Note: Using system cv_bridge from apt"
else
    echo "   colcon build --packages-select videomae_inference"
    echo ""
    echo "   ⚠ Warning: cv_bridge not installed!"
    echo "   Please install cv_bridge before building:"
    echo "     - Git: cd $WS_ROOT/src/videomae_inference && ./scripts/setup_cv_bridge.sh"
    echo "     - apt: sudo apt install ros-jazzy-cv-bridge"
fi

echo ""
echo "4. Source the workspace:"
echo "   rostao"
echo ""
echo "5. Launch the node with your model path"
echo ""
