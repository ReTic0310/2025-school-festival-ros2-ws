from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
import subprocess
import os


def detect_camera_device(context, *args, **kwargs):
    """
    Auto-detect camera device path based on device name keyword.

    Returns the detected device path or falls back to manual specification.
    """
    # Get launch configuration values
    auto_detect = context.launch_configurations.get('auto_detect', 'true').lower() == 'true'
    camera_keyword = context.launch_configurations.get('camera_device_keyword', 'eMeet')
    manual_device = context.launch_configurations.get('video_device', '/dev/video0')

    # If auto-detect is disabled, use manual device
    if not auto_detect:
        print(f"Auto-detect disabled. Using manual device: {manual_device}")
        detected_device = manual_device
    else:
        # Get the path to detect_camera.py script
        # Assuming this launch file is in <package>/launch/
        launch_file_dir = os.path.dirname(os.path.realpath(__file__))
        package_dir = os.path.dirname(launch_file_dir)
        script_path = os.path.join(package_dir, 'scripts', 'detect_camera.py')

        try:
            # Run the detection script
            result = subprocess.run(
                ['python3', script_path, camera_keyword],
                capture_output=True,
                text=True,
                check=True
            )
            # Get the last line (device path)
            detected_device = result.stdout.strip().split('\n')[-1]
            print(f"Auto-detected camera device: {detected_device}")
        except Exception as e:
            print(f"Camera auto-detection failed: {e}")
            print(f"Falling back to manual device: {manual_device}")
            detected_device = manual_device

    # Create USB Camera Node with detected device
    usb_cam_node = Node(
        package='usb_cam',
        executable='usb_cam_node_exe',
        name='usb_cam_node',
        output='screen',
        parameters=[{
            'video_device': detected_device,
            'image_width': int(context.launch_configurations.get('image_width', '640')),
            'image_height': int(context.launch_configurations.get('image_height', '480')),
            'framerate': float(context.launch_configurations.get('framerate', '30')),
            'pixel_format': context.launch_configurations.get('pixel_format', 'yuyv'),
            'camera_name': context.launch_configurations.get('camera_name', 'usb_camera'),
            'camera_frame_id': 'camera_optical_frame',
            'io_method': 'mmap',
        }],
        remappings=[
            ('/image_raw', '/camera/image_raw'),
        ],
    )

    # Determine input topic for VideoMAE based on use_matting
    use_matting = context.launch_configurations.get('use_matting', 'false').lower() == 'true'
    videomae_input_topic = '/camera/image_matted' if use_matting else '/camera/image_raw'

    print(f"Use matting: {use_matting}")
    print(f"VideoMAE will subscribe to: {videomae_input_topic}")

    # Create RVM Matting Node (only if use_matting is enabled)
    nodes_to_launch = [usb_cam_node]

    if use_matting:
        rvm_node = Node(
            package='videomae_inference',
            executable='rvm_matting_node',
            name='rvm_matting_node',
            output='screen',
            parameters=[{
                'input_topic': '/camera/image_raw',
                'output_topic': '/camera/image_matted',
                'mask_topic': '/camera/matting_mask',
                'publish_mask': context.launch_configurations.get('publish_mask', 'false').lower() == 'true',
                'background_color': context.launch_configurations.get('background_color', '#00C8C8'),
                'downsample_ratio': float(context.launch_configurations.get('downsample_ratio', '0.25')),
                'model_type': context.launch_configurations.get('rvm_model_type', 'resnet50'),
            }],
        )
        nodes_to_launch.append(rvm_node)

    # Create VideoMAE Inference Node
    videomae_node = Node(
        package='videomae_inference',
        executable='videomae_inference_node',
        name='videomae_inference_node',
        output='screen',
        parameters=[{
            'model_path': context.launch_configurations.get('model_path', ''),
            'input_topic': videomae_input_topic,
            'output_topic': context.launch_configurations.get('output_topic', '/videomae/classification'),
            'num_frames': int(context.launch_configurations.get('num_frames', '16')),
            'confidence_threshold': float(context.launch_configurations.get('confidence_threshold', '0.7')),
            'stable_duration': float(context.launch_configurations.get('stable_duration', '0.2')),
            'frame_skip': int(context.launch_configurations.get('frame_skip', '1')),
        }],
    )
    nodes_to_launch.append(videomae_node)

    return nodes_to_launch


def generate_launch_description():
    """
    Integrated launch file for USB camera and VideoMAE inference with auto-detection.

    This launch file starts:
    1. usb_cam node - captures video from USB camera and publishes to /camera/image_raw
    2. videomae_inference_node - subscribes to /camera/image_raw and publishes classification results

    Features:
    - Auto-detects USB camera device by name (default: 'eMeet')
    - Falls back to manual device specification if auto-detection fails
    """

    # ========== Camera Auto-Detection Parameters ==========
    auto_detect_arg = DeclareLaunchArgument(
        'auto_detect',
        default_value='true',
        description='Enable camera device auto-detection (true/false)'
    )

    camera_device_keyword_arg = DeclareLaunchArgument(
        'camera_device_keyword',
        default_value='eMeet',
        description='Keyword to search in camera device name (e.g., eMeet, C960, Logitech)'
    )

    # ========== USB Camera Parameters ==========
    video_device_arg = DeclareLaunchArgument(
        'video_device',
        default_value='/dev/video0',
        description='Video device path (used when auto_detect=false or as fallback)'
    )

    image_width_arg = DeclareLaunchArgument(
        'image_width',
        default_value='640',
        description='Camera image width in pixels'
    )

    image_height_arg = DeclareLaunchArgument(
        'image_height',
        default_value='480',
        description='Camera image height in pixels'
    )

    framerate_arg = DeclareLaunchArgument(
        'framerate',
        default_value='30',
        description='Camera framerate (fps)'
    )

    pixel_format_arg = DeclareLaunchArgument(
        'pixel_format',
        default_value='yuyv',
        description='Pixel format (yuyv, mjpeg, etc.)'
    )

    camera_name_arg = DeclareLaunchArgument(
        'camera_name',
        default_value='usb_camera',
        description='Camera name for identification'
    )

    # ========== RVM Matting Parameters ==========
    use_matting_arg = DeclareLaunchArgument(
        'use_matting',
        default_value='false',
        description='Enable RVM matting (true/false)'
    )

    background_color_arg = DeclareLaunchArgument(
        'background_color',
        default_value='#00C8C8',
        description='Background color for matting (hex format, e.g., #00C8C8)'
    )

    publish_mask_arg = DeclareLaunchArgument(
        'publish_mask',
        default_value='false',
        description='Publish alpha mask to /camera/matting_mask (true/false)'
    )

    downsample_ratio_arg = DeclareLaunchArgument(
        'downsample_ratio',
        default_value='0.25',
        description='RVM downsample ratio (default: 0.25 for balance of speed and quality)'
    )

    rvm_model_type_arg = DeclareLaunchArgument(
        'rvm_model_type',
        default_value='resnet50',
        description='RVM model type (mobilenetv3 or resnet50)'
    )

    # ========== VideoMAE Inference Parameters ==========
    model_path_arg = DeclareLaunchArgument(
        'model_path',
        default_value='/home/ifl_admin/ros2_tao_ws/models/videomae_v1',
        description='Path to the fine-tuned VideoMAEV2 model directory'
    )

    input_topic_arg = DeclareLaunchArgument(
        'input_topic',
        default_value='/camera/image_raw',
        description='Input video topic (sensor_msgs/Image)'
    )

    output_topic_arg = DeclareLaunchArgument(
        'output_topic',
        default_value='/videomae/classification',
        description='Output classification topic (std_msgs/String)'
    )

    num_frames_arg = DeclareLaunchArgument(
        'num_frames',
        default_value='16',
        description='Number of frames to buffer for inference'
    )

    confidence_threshold_arg = DeclareLaunchArgument(
        'confidence_threshold',
        default_value='0.45',
        description='Minimum confidence threshold for publishing results (0.0-1.0)'
    )

    stable_duration_arg = DeclareLaunchArgument(
        'stable_duration',
        default_value='0.2',
        description='Duration (seconds) for stable prediction before publishing'
    )

    frame_skip_arg = DeclareLaunchArgument(
        'frame_skip',
        default_value='1',
        description='Process every Nth frame (1 = process all frames)'
    )

    return LaunchDescription([
        # Camera Auto-Detection arguments
        auto_detect_arg,
        camera_device_keyword_arg,
        # USB Camera arguments
        video_device_arg,
        image_width_arg,
        image_height_arg,
        framerate_arg,
        pixel_format_arg,
        camera_name_arg,
        # RVM Matting arguments
        use_matting_arg,
        background_color_arg,
        publish_mask_arg,
        downsample_ratio_arg,
        rvm_model_type_arg,
        # VideoMAE arguments
        model_path_arg,
        input_topic_arg,
        output_topic_arg,
        num_frames_arg,
        confidence_threshold_arg,
        stable_duration_arg,
        frame_skip_arg,
        # OpaqueFunction to handle dynamic camera detection and node creation
        OpaqueFunction(function=detect_camera_device),
    ])
