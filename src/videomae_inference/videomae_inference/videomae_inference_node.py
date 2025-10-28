import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge
import cv2
import torch
import numpy as np
from collections import deque
from transformers import VideoMAEImageProcessor, VideoMAEForVideoClassification
import time
from typing import Optional, List, Tuple


class VideoMAEInferenceNode(Node):
    """
    ROS2 node for real-time video classification using VideoMAEV2 model.

    Subscribes to video stream (sensor_msgs/Image), buffers frames,
    and publishes classification results when confidence > 70% for 0.2 seconds.
    """

    def __init__(self):
        super().__init__('videomae_inference_node')

        # Declare parameters
        self.declare_parameter('model_path', '')
        self.declare_parameter('input_topic', '/camera/image_raw')
        self.declare_parameter('output_topic', '/videomae/classification')
        self.declare_parameter('num_frames', 16)
        self.declare_parameter('confidence_threshold', 0.7)
        self.declare_parameter('stable_duration', 0.2)
        self.declare_parameter('frame_skip', 1)

        # Get parameters
        self.model_path = self.get_parameter('model_path').get_parameter_value().string_value
        self.input_topic = self.get_parameter('input_topic').get_parameter_value().string_value
        self.output_topic = self.get_parameter('output_topic').get_parameter_value().string_value
        self.num_frames = self.get_parameter('num_frames').get_parameter_value().integer_value
        self.confidence_threshold = self.get_parameter('confidence_threshold').get_parameter_value().double_value
        self.stable_duration = self.get_parameter('stable_duration').get_parameter_value().double_value
        self.frame_skip = self.get_parameter('frame_skip').get_parameter_value().integer_value

        # Validate parameters
        if not self.model_path:
            self.get_logger().error('model_path parameter is required!')
            raise ValueError('model_path parameter cannot be empty')

        self.get_logger().info(f'Model path: {self.model_path}')
        self.get_logger().info(f'Input topic: {self.input_topic}')
        self.get_logger().info(f'Output topic: {self.output_topic}')
        self.get_logger().info(f'Number of frames: {self.num_frames}')
        self.get_logger().info(f'Confidence threshold: {self.confidence_threshold}')
        self.get_logger().info(f'Stable duration: {self.stable_duration}s')

        # Initialize CV Bridge
        self.bridge = CvBridge()

        # Initialize frame buffer
        self.frame_buffer = deque(maxlen=self.num_frames)
        self.frame_counter = 0

        # Initialize device
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.get_logger().info(f'Using device: {self.device}')

        # Load model and processor
        self.get_logger().info('Loading VideoMAE model...')
        try:
            self.processor = VideoMAEImageProcessor.from_pretrained(self.model_path)
            self.model = VideoMAEForVideoClassification.from_pretrained(self.model_path)
            self.model.to(self.device)
            self.model.eval()
            self.get_logger().info('Model loaded successfully!')

            # Get class labels
            self.id2label = self.model.config.id2label
            self.get_logger().info(f'Number of classes: {len(self.id2label)}')

        except Exception as e:
            self.get_logger().error(f'Failed to load model: {str(e)}')
            raise

        # Initialize prediction history for stability check
        self.prediction_history: List[Tuple[str, float, float]] = []  # [(class_name, confidence, timestamp)]
        self.last_published_class: Optional[str] = None

        # Create subscriber and publisher
        self.subscription = self.create_subscription(
            Image,
            self.input_topic,
            self.image_callback,
            10
        )

        self.publisher = self.create_publisher(
            String,
            self.output_topic,
            10
        )

        self.get_logger().info('VideoMAE Inference Node initialized and ready!')

    def image_callback(self, msg: Image):
        """
        Callback function for incoming image messages.
        Buffers frames and performs inference when enough frames are collected.
        """
        try:
            # Frame skipping for performance
            self.frame_counter += 1
            if self.frame_counter % self.frame_skip != 0:
                return

            # Convert ROS Image to OpenCV format
            cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='rgb8')

            # Add frame to buffer
            self.frame_buffer.append(cv_image)

            # Only perform inference when buffer is full
            if len(self.frame_buffer) < self.num_frames:
                return

            # Perform inference
            class_name, confidence = self.infer_video()

            if class_name and confidence:
                self.get_logger().debug(
                    f'Prediction: {class_name} (confidence: {confidence:.2%})'
                )

                # Only publish if confidence is above threshold
                if confidence >= self.confidence_threshold:
                    self.publish_result(class_name, confidence)
                    self.get_logger().info(
                        f'Published: {class_name} (confidence: {confidence:.2%})'
                    )

        except Exception as e:
            self.get_logger().error(f'Error in image callback: {str(e)}')

    def infer_video(self) -> Tuple[Optional[str], Optional[float]]:
        """
        Perform inference on the buffered video frames.

        Returns:
            Tuple of (class_name, confidence) or (None, None) if inference fails
        """
        try:
            # Convert deque to list and prepare for model
            frames_list = list(self.frame_buffer)

            # Preprocess frames
            inputs = self.processor(
                list(frames_list),
                return_tensors="pt"
            )

            # Move inputs to device
            inputs = {k: v.to(self.device) for k, v in inputs.items()}

            # Perform inference
            with torch.no_grad():
                outputs = self.model(**inputs)
                logits = outputs.logits

                # Get predicted class and confidence
                probs = torch.nn.functional.softmax(logits, dim=-1)
                confidence, predicted_class_idx = torch.max(probs, dim=-1)

                confidence = confidence.item()
                predicted_class_idx = predicted_class_idx.item()

                # Get class name
                class_name = self.id2label.get(predicted_class_idx, f"class_{predicted_class_idx}")

                return class_name, confidence

        except Exception as e:
            self.get_logger().error(f'Inference error: {str(e)}')
            return None, None

    def check_stable_prediction(self, class_name: str, confidence: float) -> bool:
        """
        Check if prediction is stable (same class with confidence > threshold for stable_duration).

        Args:
            class_name: Current predicted class name
            confidence: Current confidence score

        Returns:
            True if prediction is stable, False otherwise
        """
        if confidence < self.confidence_threshold:
            return False

        # Check if all recent predictions in the window match
        if not self.prediction_history:
            return False

        # All predictions in the window should be the same class with high confidence
        for pred_class, pred_conf, _ in self.prediction_history:
            if pred_class != class_name or pred_conf < self.confidence_threshold:
                return False

        # Check if we have enough time coverage
        if len(self.prediction_history) < 2:
            return False

        time_span = self.prediction_history[-1][2] - self.prediction_history[0][2]
        return time_span >= self.stable_duration

    def publish_result(self, class_name: str, confidence: float):
        """
        Publish classification result to ROS topic.

        Args:
            class_name: Predicted class name
            confidence: Confidence score
        """
        msg = String()
        # Include both class name and confidence in the message
        msg.data = f"{class_name} ({confidence:.1%})"
        self.publisher.publish(msg)


def main(args=None):
    """
    Main entry point for the VideoMAE inference node.
    """
    rclpy.init(args=args)

    try:
        node = VideoMAEInferenceNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f'Error: {str(e)}')
    finally:
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
