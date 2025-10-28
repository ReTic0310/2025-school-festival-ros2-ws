#!/usr/bin/env bash

# Setup ROS2 environment
source /home/ifl_admin/envscript/ros_tao_ws.sh

MODELS_DIR="/home/ifl_admin/ros2_tao_ws/models"
USE_MATTING="false"
BACKGROUND_COLOR="#00C8C8"
CONFIDENCE_THRESHOLD="0.45"

# Function to list available models
list_models() {
    echo "Available models:"
    local i=1
    for model_dir in "$MODELS_DIR"/*/; do
        if [ -d "$model_dir" ]; then
            model_name=$(basename "$model_dir")
            # Check if model has required files
            if [ -f "$model_dir/config.json" ] && [ -f "$model_dir/preprocessor_config.json" ]; then
                echo "  [$i] $model_name"
                AVAILABLE_MODELS[$i]="$model_dir"
                ((i++))
            fi
        fi
    done
}

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        --use-matted|--use-matting)
            USE_MATTING="true"
            shift
            ;;
        --background-color)
            BACKGROUND_COLOR="$2"
            shift 2
            ;;
        --confidence)
            CONFIDENCE_THRESHOLD="$2"
            shift 2
            ;;
        *)
            # If not a flag, assume it's the model path
            if [ -z "$MODEL_ARG" ]; then
                MODEL_ARG="$1"
            fi
            shift
            ;;
    esac
done

# Check if model path is provided as argument
if [ -n "$MODEL_ARG" ]; then
    # Model specified as argument
    if [ -d "$MODELS_DIR/$MODEL_ARG" ]; then
        MODEL_PATH="$MODELS_DIR/$MODEL_ARG"
        echo "Using model: $MODEL_ARG"
    elif [ -d "$MODEL_ARG" ]; then
        MODEL_PATH="$MODEL_ARG"
        echo "Using model: $MODEL_ARG"
    else
        echo "Error: Model '$MODEL_ARG' not found!"
        echo ""
        list_models
        exit 1
    fi
else
    # Interactive model selection
    declare -A AVAILABLE_MODELS

    echo "========================================="
    echo "  VideoMAE Model Selector"
    echo "========================================="
    echo ""

    list_models

    if [ ${#AVAILABLE_MODELS[@]} -eq 0 ]; then
        echo ""
        echo "Error: No valid models found in $MODELS_DIR"
        exit 1
    fi

    echo ""
    read -p "Select model number [1]: " selection

    # Default to 1 if no input
    selection=${selection:-1}

    if [ -n "${AVAILABLE_MODELS[$selection]}" ]; then
        MODEL_PATH="${AVAILABLE_MODELS[$selection]}"
        echo "Selected: $(basename "$MODEL_PATH")"
    else
        echo "Invalid selection!"
        exit 1
    fi
fi

echo ""
echo "========================================="
echo "Starting VideoMAE system with:"
echo "  Model: $(basename "$MODEL_PATH")"
echo "  Matting: $USE_MATTING"
if [ "$USE_MATTING" = "true" ]; then
    echo "  Background Color: $BACKGROUND_COLOR"
fi
echo "  Confidence Threshold: ${CONFIDENCE_THRESHOLD} ($(echo "$CONFIDENCE_THRESHOLD * 100" | bc)%)"
echo "========================================="
echo ""
echo "Components:"
echo "  - USB Camera Node (auto-detect eMeet camera)"
if [ "$USE_MATTING" = "true" ]; then
    echo "  - RVM Matting Node (ResNet50)"
fi
echo "  - VideoMAE Inference Node"
echo ""
echo "Press Ctrl+C to stop"
echo ""

# Launch with selected model and matting options
ros2 launch videomae_inference videomae_with_camera.launch.py \
    model_path:="$MODEL_PATH" \
    use_matting:="$USE_MATTING" \
    background_color:="$BACKGROUND_COLOR" \
    confidence_threshold:="$CONFIDENCE_THRESHOLD"
