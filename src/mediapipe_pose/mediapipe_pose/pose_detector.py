#!/usr/bin/env python3
import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import Header
from cv_bridge import CvBridge
import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python
from mediapipe.tasks.python import vision
from mediapipe_pose.msg import PoseLandmark, PoseLandmarks


class PoseDetectorNode(Node):
    """
    ROS2 node for detecting body pose using MediaPipe Pose Landmarker.
    Subscribes to image topic and publishes detected pose landmarks and visualization.
    """

    def __init__(self):
        super().__init__('pose_detector')

        # Declare parameters with high accuracy defaults
        self.declare_parameter('input_image_topic', '/camera/image_raw')
        self.declare_parameter('output_landmarks_topic', '/mediapipe/pose_landmarks')
        self.declare_parameter('output_image_topic', '/mediapipe/pose_image')
        self.declare_parameter('min_detection_confidence', 0.7)  # Higher for accuracy
        self.declare_parameter('min_tracking_confidence', 0.7)   # Higher for accuracy
        self.declare_parameter('min_presence_confidence', 0.7)   # Higher for accuracy
        self.declare_parameter('min_visibility_confidence', 0.7) # Higher for accuracy
        self.declare_parameter('model_complexity', 2)            # 0, 1, or 2 (2 = most accurate)
        self.declare_parameter('enable_segmentation', False)
        self.declare_parameter('smooth_landmarks', True)
        self.declare_parameter('queue_size', 10)

        # Get parameters
        input_topic = self.get_parameter('input_image_topic').value
        output_landmarks_topic = self.get_parameter('output_landmarks_topic').value
        output_image_topic = self.get_parameter('output_image_topic').value
        self.min_detection_confidence = self.get_parameter('min_detection_confidence').value
        self.min_tracking_confidence = self.get_parameter('min_tracking_confidence').value
        self.min_presence_confidence = self.get_parameter('min_presence_confidence').value
        self.min_visibility_confidence = self.get_parameter('min_visibility_confidence').value
        self.model_complexity = self.get_parameter('model_complexity').value
        self.enable_segmentation = self.get_parameter('enable_segmentation').value
        self.smooth_landmarks = self.get_parameter('smooth_landmarks').value
        queue_size = self.get_parameter('queue_size').value

        # Log parameters
        self.get_logger().info('=== MediaPipe Pose Detector Parameters ===')
        self.get_logger().info(f'Input topic: {input_topic}')
        self.get_logger().info(f'Output landmarks topic: {output_landmarks_topic}')
        self.get_logger().info(f'Output image topic: {output_image_topic}')
        self.get_logger().info(f'Min detection confidence: {self.min_detection_confidence}')
        self.get_logger().info(f'Min tracking confidence: {self.min_tracking_confidence}')
        self.get_logger().info(f'Min presence confidence: {self.min_presence_confidence}')
        self.get_logger().info(f'Min visibility confidence: {self.min_visibility_confidence}')
        self.get_logger().info(f'Model complexity: {self.model_complexity}')
        self.get_logger().info(f'Enable segmentation: {self.enable_segmentation}')
        self.get_logger().info(f'Smooth landmarks: {self.smooth_landmarks}')
        self.get_logger().info('=========================================')

        # Initialize CV Bridge
        self.bridge = CvBridge()

        # Initialize MediaPipe Pose (legacy solution for real-time processing)
        self.mp_pose = mp.solutions.pose
        self.mp_drawing = mp.solutions.drawing_utils
        self.mp_drawing_styles = mp.solutions.drawing_styles

        # Create Pose object with high accuracy settings
        self.pose = self.mp_pose.Pose(
            static_image_mode=True,  # Use IMAGE mode as requested
            model_complexity=self.model_complexity,
            smooth_landmarks=self.smooth_landmarks,
            enable_segmentation=self.enable_segmentation,
            min_detection_confidence=self.min_detection_confidence,
            min_tracking_confidence=self.min_tracking_confidence
        )

        # Create publishers
        self.landmarks_pub = self.create_publisher(
            PoseLandmarks,
            output_landmarks_topic,
            queue_size
        )
        self.image_pub = self.create_publisher(
            Image,
            output_image_topic,
            queue_size
        )

        # Create subscriber
        self.image_sub = self.create_subscription(
            Image,
            input_topic,
            self.image_callback,
            queue_size
        )

        self.get_logger().info('Pose Detector Node initialized successfully!')

    def image_callback(self, msg):
        """
        Callback function for input image topic.
        Processes image and publishes pose landmarks and visualization.
        """
        try:
            # Convert ROS Image to OpenCV format
            cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')

            # Convert BGR to RGB for MediaPipe
            rgb_image = cv2.cvtColor(cv_image, cv2.COLOR_BGR2RGB)

            # Process the image
            results = self.pose.process(rgb_image)

            # Create visualization image
            annotated_image = cv_image.copy()

            if results.pose_landmarks:
                # Draw pose landmarks on the image
                self.mp_drawing.draw_landmarks(
                    annotated_image,
                    results.pose_landmarks,
                    self.mp_pose.POSE_CONNECTIONS,
                    landmark_drawing_spec=self.mp_drawing_styles.get_default_pose_landmarks_style()
                )

                # Create and publish landmarks message
                landmarks_msg = PoseLandmarks()
                landmarks_msg.header = Header()
                landmarks_msg.header.stamp = self.get_clock().now().to_msg()
                landmarks_msg.header.frame_id = msg.header.frame_id

                # Convert MediaPipe landmarks to custom message
                for landmark in results.pose_landmarks.landmark:
                    pose_landmark = PoseLandmark()
                    pose_landmark.x = landmark.x
                    pose_landmark.y = landmark.y
                    pose_landmark.z = landmark.z
                    pose_landmark.visibility = landmark.visibility

                    # MediaPipe's legacy Pose doesn't have 'presence', so we use visibility
                    pose_landmark.presence = landmark.visibility

                    # Filter based on confidence thresholds
                    if (landmark.visibility >= self.min_visibility_confidence and
                        landmark.visibility >= self.min_presence_confidence):
                        landmarks_msg.landmarks.append(pose_landmark)

                # Only publish if we have valid landmarks
                if len(landmarks_msg.landmarks) > 0:
                    self.landmarks_pub.publish(landmarks_msg)
                    self.get_logger().debug(f'Published {len(landmarks_msg.landmarks)} landmarks')
            else:
                self.get_logger().debug('No pose detected in this frame')

            # Publish visualization image
            try:
                image_msg = self.bridge.cv2_to_imgmsg(annotated_image, encoding='bgr8')
                image_msg.header = msg.header
                self.image_pub.publish(image_msg)
            except Exception as e:
                self.get_logger().error(f'Failed to publish visualization image: {e}')

        except Exception as e:
            self.get_logger().error(f'Error processing image: {e}')

    def destroy_node(self):
        """Clean up resources before shutting down."""
        self.pose.close()
        super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = PoseDetectorNode()

    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
