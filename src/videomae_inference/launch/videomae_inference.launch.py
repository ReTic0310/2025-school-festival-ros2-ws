from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    """
    Launch file for VideoMAE inference node with configurable parameters.
    """

    # Declare launch arguments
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
        description='Minimum confidence threshold for publishing results'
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

    # Create VideoMAE inference node
    videomae_node = Node(
        package='videomae_inference',
        executable='videomae_inference_node',
        name='videomae_inference_node',
        output='screen',
        parameters=[{
            'model_path': LaunchConfiguration('model_path'),
            'input_topic': LaunchConfiguration('input_topic'),
            'output_topic': LaunchConfiguration('output_topic'),
            'num_frames': LaunchConfiguration('num_frames'),
            'confidence_threshold': LaunchConfiguration('confidence_threshold'),
            'stable_duration': LaunchConfiguration('stable_duration'),
            'frame_skip': LaunchConfiguration('frame_skip'),
        }],
    )

    return LaunchDescription([
        model_path_arg,
        input_topic_arg,
        output_topic_arg,
        num_frames_arg,
        confidence_threshold_arg,
        stable_duration_arg,
        frame_skip_arg,
        videomae_node,
    ])
