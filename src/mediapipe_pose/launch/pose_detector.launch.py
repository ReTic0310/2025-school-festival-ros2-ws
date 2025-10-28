#!/usr/bin/env python3
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    """
    Launch file for MediaPipe Pose Detector node.
    Allows customization of all parameters via command line arguments.
    """

    # Declare launch arguments
    input_image_topic_arg = DeclareLaunchArgument(
        'input_image_topic',
        default_value='/camera/image_raw',
        description='Input image topic name'
    )

    output_landmarks_topic_arg = DeclareLaunchArgument(
        'output_landmarks_topic',
        default_value='/mediapipe/pose_landmarks',
        description='Output pose landmarks topic name'
    )

    output_image_topic_arg = DeclareLaunchArgument(
        'output_image_topic',
        default_value='/mediapipe/pose_image',
        description='Output visualization image topic name'
    )

    min_detection_confidence_arg = DeclareLaunchArgument(
        'min_detection_confidence',
        default_value='0.7',
        description='Minimum confidence for pose detection (0.0-1.0)'
    )

    min_tracking_confidence_arg = DeclareLaunchArgument(
        'min_tracking_confidence',
        default_value='0.7',
        description='Minimum confidence for pose tracking (0.0-1.0)'
    )

    min_presence_confidence_arg = DeclareLaunchArgument(
        'min_presence_confidence',
        default_value='0.7',
        description='Minimum confidence for landmark presence (0.0-1.0)'
    )

    min_visibility_confidence_arg = DeclareLaunchArgument(
        'min_visibility_confidence',
        default_value='0.7',
        description='Minimum confidence for landmark visibility (0.0-1.0)'
    )

    model_complexity_arg = DeclareLaunchArgument(
        'model_complexity',
        default_value='2',
        description='Model complexity: 0 (lite), 1 (full), 2 (heavy) - Higher = more accurate'
    )

    enable_segmentation_arg = DeclareLaunchArgument(
        'enable_segmentation',
        default_value='false',
        description='Enable segmentation mask generation'
    )

    smooth_landmarks_arg = DeclareLaunchArgument(
        'smooth_landmarks',
        default_value='true',
        description='Enable landmark smoothing'
    )

    queue_size_arg = DeclareLaunchArgument(
        'queue_size',
        default_value='10',
        description='ROS2 publisher/subscriber queue size'
    )

    # Create pose detector node
    pose_detector_node = Node(
        package='mediapipe_pose',
        executable='pose_detector',
        name='pose_detector',
        output='screen',
        parameters=[{
            'input_image_topic': LaunchConfiguration('input_image_topic'),
            'output_landmarks_topic': LaunchConfiguration('output_landmarks_topic'),
            'output_image_topic': LaunchConfiguration('output_image_topic'),
            'min_detection_confidence': LaunchConfiguration('min_detection_confidence'),
            'min_tracking_confidence': LaunchConfiguration('min_tracking_confidence'),
            'min_presence_confidence': LaunchConfiguration('min_presence_confidence'),
            'min_visibility_confidence': LaunchConfiguration('min_visibility_confidence'),
            'model_complexity': LaunchConfiguration('model_complexity'),
            'enable_segmentation': LaunchConfiguration('enable_segmentation'),
            'smooth_landmarks': LaunchConfiguration('smooth_landmarks'),
            'queue_size': LaunchConfiguration('queue_size'),
        }]
    )

    return LaunchDescription([
        input_image_topic_arg,
        output_landmarks_topic_arg,
        output_image_topic_arg,
        min_detection_confidence_arg,
        min_tracking_confidence_arg,
        min_presence_confidence_arg,
        min_visibility_confidence_arg,
        model_complexity_arg,
        enable_segmentation_arg,
        smooth_landmarks_arg,
        queue_size_arg,
        pose_detector_node
    ])
