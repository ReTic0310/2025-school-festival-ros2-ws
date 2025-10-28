import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2
import torch
import numpy as np
from typing import Optional, Tuple


class RVMMattingNode(Node):
    """
    ROS2 node for real-time video matting using Robust Video Matting (RVM).

    Subscribes to video stream, performs matting, and publishes:
    - Matted image with custom background color
    - Alpha mask (optional)
    """

    def __init__(self):
        super().__init__('rvm_matting_node')

        # Declare parameters
        self.declare_parameter('input_topic', '/image_raw')
        self.declare_parameter('output_topic', '/camera/image_matted')
        self.declare_parameter('mask_topic', '/camera/matting_mask')
        self.declare_parameter('publish_mask', False)
        self.declare_parameter('background_color', '#00C8C8')
        self.declare_parameter('downsample_ratio', 0.25)
        self.declare_parameter('model_type', 'resnet50')

        # Get parameters
        self.input_topic = self.get_parameter('input_topic').get_parameter_value().string_value
        self.output_topic = self.get_parameter('output_topic').get_parameter_value().string_value
        self.mask_topic = self.get_parameter('mask_topic').get_parameter_value().string_value
        self.publish_mask = self.get_parameter('publish_mask').get_parameter_value().bool_value
        background_color_hex = self.get_parameter('background_color').get_parameter_value().string_value
        self.downsample_ratio = self.get_parameter('downsample_ratio').get_parameter_value().double_value
        self.model_type = self.get_parameter('model_type').get_parameter_value().string_value

        # Parse background color
        self.background_color = self._parse_hex_color(background_color_hex)

        self.get_logger().info(f'Input topic: {self.input_topic}')
        self.get_logger().info(f'Output topic: {self.output_topic}')
        self.get_logger().info(f'Background color: {background_color_hex} -> RGB{self.background_color}')
        self.get_logger().info(f'Downsample ratio: {self.downsample_ratio}')
        self.get_logger().info(f'Model type: {self.model_type}')

        # Initialize CV Bridge
        self.bridge = CvBridge()

        # Initialize device
        self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
        self.get_logger().info(f'Using device: {self.device}')

        # Load RVM model
        self.get_logger().info(f'Loading RVM model ({self.model_type})...')
        try:
            self.model = torch.hub.load(
                "PeterL1n/RobustVideoMatting",
                self.model_type,
                trust_repo=True
            )
            self.model.to(self.device)
            self.model.eval()
            self.get_logger().info('RVM model loaded successfully!')
        except Exception as e:
            self.get_logger().error(f'Failed to load RVM model: {str(e)}')
            raise

        # RVM recurrent states
        self.rec = [None] * 4  # Recurrent states for temporal consistency

        # Create subscribers and publishers
        self.subscription = self.create_subscription(
            Image,
            self.input_topic,
            self.image_callback,
            10
        )

        self.matted_publisher = self.create_publisher(
            Image,
            self.output_topic,
            10
        )

        if self.publish_mask:
            self.mask_publisher = self.create_publisher(
                Image,
                self.mask_topic,
                10
            )

        self.get_logger().info('RVM Matting Node initialized and ready!')

    def _parse_hex_color(self, hex_color: str) -> Tuple[int, int, int]:
        """
        Parse hex color string to RGB tuple.

        Args:
            hex_color: Hex color string (e.g., '#00C8C8' or '00C8C8')

        Returns:
            RGB tuple (0-255)
        """
        hex_color = hex_color.lstrip('#')
        return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))

    def image_callback(self, msg: Image):
        """
        Callback function for incoming image messages.
        Performs matting and publishes results.
        """
        try:
            # Convert ROS Image to OpenCV format (RGB)
            cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='rgb8')

            # Perform matting
            matted_image, alpha_mask = self.perform_matting(cv_image)

            if matted_image is not None:
                # Publish matted image
                matted_msg = self.bridge.cv2_to_imgmsg(matted_image, encoding='rgb8')
                matted_msg.header = msg.header
                self.matted_publisher.publish(matted_msg)

                # Publish mask if requested
                if self.publish_mask and alpha_mask is not None:
                    # Convert alpha mask to 8-bit grayscale
                    mask_8bit = (alpha_mask * 255).astype(np.uint8)
                    mask_msg = self.bridge.cv2_to_imgmsg(mask_8bit, encoding='mono8')
                    mask_msg.header = msg.header
                    self.mask_publisher.publish(mask_msg)

        except Exception as e:
            self.get_logger().error(f'Error in image callback: {str(e)}')

    def perform_matting(self, image: np.ndarray) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
        """
        Perform video matting on input image.

        Args:
            image: Input RGB image (H, W, 3) in range [0, 255]

        Returns:
            Tuple of (matted_image, alpha_mask) or (None, None) if failed
        """
        try:
            # Convert to tensor and normalize to [0, 1]
            src = torch.from_numpy(image).permute(2, 0, 1).float() / 255.0
            src = src.unsqueeze(0).to(self.device)  # (1, 3, H, W)

            # Run RVM inference
            with torch.no_grad():
                fgr, pha, *self.rec = self.model(src, *self.rec, self.downsample_ratio)

            # Convert outputs back to numpy
            fgr = fgr[0].cpu().permute(1, 2, 0).numpy()  # (H, W, 3)
            pha = pha[0, 0].cpu().numpy()  # (H, W)

            # Create background with specified color
            background = np.ones_like(fgr) * np.array(self.background_color) / 255.0

            # Composite foreground over background using alpha
            pha_expanded = np.expand_dims(pha, axis=2)
            composite = fgr * pha_expanded + background * (1 - pha_expanded)

            # Convert back to uint8 [0, 255]
            composite = (composite * 255).astype(np.uint8)

            return composite, pha

        except Exception as e:
            self.get_logger().error(f'Matting error: {str(e)}')
            return None, None


def main(args=None):
    """
    Main entry point for the RVM matting node.
    """
    rclpy.init(args=args)

    try:
        node = RVMMattingNode()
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
