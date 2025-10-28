import rclpy
from rclpy.node import Node
from sensor_msgs.msg import Image
from std_msgs.msg import String
from cv_bridge import CvBridge
import cv2
import numpy as np
from typing import Optional, Tuple
import threading
import time
from collections import deque


class VideoMAEViewerNode(Node):
    """
    Modern ROS2 node for visualizing VideoMAE classification results.

    Features:
    - 1920x1080 HD display
    - Modern UI with gradients and smooth animations
    - Real-time FPS counter
    - Confidence bar visualization
    - Thread-safe operation
    """

    def __init__(self):
        super().__init__('videomae_viewer_node')

        # Declare parameters
        self.declare_parameter('image_topic', '/camera/image_raw')
        self.declare_parameter('classification_topic', '/videomae/classification')
        self.declare_parameter('window_name', 'VideoMAE - Action Recognition')
        self.declare_parameter('display_width', 1920)
        self.declare_parameter('display_height', 1080)
        self.declare_parameter('update_rate', 30.0)

        # Get parameters
        self.image_topic = self.get_parameter('image_topic').get_parameter_value().string_value
        self.classification_topic = self.get_parameter('classification_topic').get_parameter_value().string_value
        self.window_name = self.get_parameter('window_name').get_parameter_value().string_value
        self.display_width = self.get_parameter('display_width').get_parameter_value().integer_value
        self.display_height = self.get_parameter('display_height').get_parameter_value().integer_value
        self.update_rate = self.get_parameter('update_rate').get_parameter_value().double_value

        self.get_logger().info(f'Image topic: {self.image_topic}')
        self.get_logger().info(f'Classification topic: {self.classification_topic}')
        self.get_logger().info(f'Display resolution: {self.display_width}x{self.display_height}')

        # Initialize CV Bridge
        self.bridge = CvBridge()

        # Thread-safe state management
        self.lock = threading.Lock()
        self.current_image: Optional[np.ndarray] = None
        self.current_classification: Optional[str] = None
        self.current_action: Optional[str] = None
        self.current_confidence: float = 0.0
        self.running = True

        # FPS calculation
        self.frame_times = deque(maxlen=30)
        self.last_frame_time = time.time()

        # Animation state
        self.confidence_bar_width = 0.0  # Smooth animation
        self.target_confidence = 0.0

        # Create subscribers
        self.image_subscription = self.create_subscription(
            Image,
            self.image_topic,
            self.image_callback,
            10
        )

        self.classification_subscription = self.create_subscription(
            String,
            self.classification_topic,
            self.classification_callback,
            10
        )

        # Create timer for display updates
        timer_period = 1.0 / self.update_rate
        self.display_timer = self.create_timer(timer_period, self.display_update)

        # Create OpenCV window
        cv2.namedWindow(self.window_name, cv2.WINDOW_NORMAL)
        cv2.resizeWindow(self.window_name, self.display_width, self.display_height)

        self.get_logger().info('VideoMAE Viewer Node initialized!')
        self.get_logger().info('Press "q" or ESC to quit')

    def classification_callback(self, msg: String):
        """Update classification results (thread-safe)"""
        with self.lock:
            self.current_classification = msg.data
            # Parse action and confidence from format "action (XX.X%)"
            if '(' in msg.data and ')' in msg.data:
                parts = msg.data.split('(')
                self.current_action = parts[0].strip()
                confidence_str = parts[1].replace(')', '').replace('%', '').strip()
                try:
                    self.current_confidence = float(confidence_str) / 100.0
                    self.target_confidence = self.current_confidence
                except ValueError:
                    self.current_confidence = 0.0
            else:
                self.current_action = msg.data
                self.current_confidence = 0.0

    def image_callback(self, msg: Image):
        """Update current image (thread-safe)"""
        try:
            cv_image = self.bridge.imgmsg_to_cv2(msg, desired_encoding='bgr8')
            with self.lock:
                self.current_image = cv_image
        except Exception as e:
            self.get_logger().error(f'Error in image callback: {str(e)}')

    def display_update(self):
        """Main display update loop with modern UI"""
        try:
            # Calculate FPS
            current_time = time.time()
            self.frame_times.append(current_time - self.last_frame_time)
            self.last_frame_time = current_time
            fps = len(self.frame_times) / sum(self.frame_times) if self.frame_times else 0

            # Get current state (thread-safe)
            with self.lock:
                if self.current_image is None:
                    key = cv2.waitKey(1) & 0xFF
                    if key in [ord('q'), 27]:  # q or ESC
                        self.shutdown()
                    return

                display_image = self.current_image.copy()
                action = self.current_action
                confidence = self.current_confidence

            # Smooth confidence bar animation
            self.confidence_bar_width += (self.target_confidence - self.confidence_bar_width) * 0.15

            # Resize to target display size
            display_image = cv2.resize(display_image, (self.display_width, self.display_height))

            # Create canvas with dark background
            canvas = np.zeros((self.display_height, self.display_width, 3), dtype=np.uint8)
            canvas.fill(15)  # Dark background

            # Place video in center with padding
            video_height = self.display_height - 200
            video_width = int(video_height * display_image.shape[1] / display_image.shape[0])
            video_x = (self.display_width - video_width) // 2
            video_y = 100

            resized_video = cv2.resize(display_image, (video_width, video_height))

            # Add shadow effect around video
            self._draw_shadow(canvas, video_x, video_y, video_width, video_height)

            # Place video on canvas
            canvas[video_y:video_y+video_height, video_x:video_x+video_width] = resized_video

            # Draw modern UI elements
            self._draw_header(canvas)
            self._draw_action_display(canvas, action, confidence)
            self._draw_confidence_bar(canvas, self.confidence_bar_width)
            self._draw_status_panel(canvas, fps)
            self._draw_footer(canvas, action)

            # Display
            cv2.imshow(self.window_name, canvas)

            # Handle key press
            key = cv2.waitKey(1) & 0xFF
            if key in [ord('q'), 27]:  # q or ESC
                self.shutdown()

        except Exception as e:
            self.get_logger().error(f'Error in display update: {str(e)}')

    def _draw_shadow(self, canvas: np.ndarray, x: int, y: int, w: int, h: int):
        """Draw soft shadow effect"""
        shadow_offset = 10
        shadow_size = 20
        shadow = np.zeros((h + shadow_size * 2, w + shadow_size * 2, 3), dtype=np.uint8)
        cv2.rectangle(shadow, (shadow_size, shadow_size),
                     (w + shadow_size, h + shadow_size), (255, 255, 255), -1)
        shadow = cv2.GaussianBlur(shadow, (51, 51), 0)

        # Overlay shadow
        y1 = max(0, y - shadow_size + shadow_offset)
        y2 = min(canvas.shape[0], y + h + shadow_size + shadow_offset)
        x1 = max(0, x - shadow_size + shadow_offset)
        x2 = min(canvas.shape[1], x + w + shadow_size + shadow_offset)

        shadow_crop = shadow[
            (y1 - (y - shadow_size + shadow_offset)):(y2 - (y - shadow_size + shadow_offset)),
            (x1 - (x - shadow_size + shadow_offset)):(x2 - (x - shadow_size + shadow_offset))
        ]

        if shadow_crop.shape[0] > 0 and shadow_crop.shape[1] > 0:
            alpha = shadow_crop.astype(float) / 255.0 * 0.3
            canvas[y1:y2, x1:x2] = (canvas[y1:y2, x1:x2] * (1 - alpha) +
                                    shadow_crop * alpha).astype(np.uint8)

    def _draw_header(self, canvas: np.ndarray):
        """Draw modern header with gradient"""
        # Gradient background
        gradient = self._create_gradient(self.display_width, 80, (30, 30, 50), (15, 15, 30))
        canvas[0:80, :] = gradient

        # Title text
        title = "VideoMAE - Real-time Action Recognition"
        cv2.putText(canvas, title, (40, 50), cv2.FONT_HERSHEY_DUPLEX,
                   1.2, (255, 255, 255), 2, cv2.LINE_AA)

    def _draw_action_display(self, canvas: np.ndarray, action: Optional[str], confidence: float):
        """Draw large action display panel"""
        panel_y = 100
        panel_x = 50
        panel_width = 400
        panel_height = 200

        if action:
            # Semi-transparent panel
            overlay = canvas.copy()
            self._draw_rounded_rectangle(overlay, panel_x, panel_y, panel_width, panel_height,
                                        (40, 40, 60), -1, 20)
            cv2.addWeighted(overlay, 0.85, canvas, 0.15, 0, canvas)

            # Get action color
            color = self._get_color_for_action(action)

            # Action text
            action_text = action.upper()
            font_scale = 1.8
            thickness = 3

            (text_w, text_h), _ = cv2.getTextSize(action_text, cv2.FONT_HERSHEY_DUPLEX,
                                                   font_scale, thickness)

            text_x = panel_x + (panel_width - text_w) // 2
            text_y = panel_y + 80

            # Shadow
            cv2.putText(canvas, action_text, (text_x + 3, text_y + 3),
                       cv2.FONT_HERSHEY_DUPLEX, font_scale, (0, 0, 0), thickness + 1, cv2.LINE_AA)
            # Main text
            cv2.putText(canvas, action_text, (text_x, text_y),
                       cv2.FONT_HERSHEY_DUPLEX, font_scale, color, thickness, cv2.LINE_AA)

            # Confidence percentage
            conf_text = f"{confidence * 100:.1f}%"
            cv2.putText(canvas, conf_text, (panel_x + 30, panel_y + 150),
                       cv2.FONT_HERSHEY_DUPLEX, 1.2, (200, 200, 200), 2, cv2.LINE_AA)

            # Label
            cv2.putText(canvas, "DETECTED ACTION", (panel_x + 30, panel_y + 35),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (150, 150, 150), 1, cv2.LINE_AA)
        else:
            # Waiting state
            overlay = canvas.copy()
            self._draw_rounded_rectangle(overlay, panel_x, panel_y, panel_width, panel_height,
                                        (30, 30, 50), -1, 20)
            cv2.addWeighted(overlay, 0.85, canvas, 0.15, 0, canvas)

            cv2.putText(canvas, "WAITING...", (panel_x + 80, panel_y + 110),
                       cv2.FONT_HERSHEY_DUPLEX, 1.5, (100, 100, 100), 2, cv2.LINE_AA)

    def _draw_confidence_bar(self, canvas: np.ndarray, confidence: float):
        """Draw animated confidence bar"""
        bar_x = 50
        bar_y = self.display_height - 120
        bar_width = 500
        bar_height = 40

        # Background
        self._draw_rounded_rectangle(canvas, bar_x, bar_y, bar_width, bar_height,
                                     (30, 30, 50), -1, 10)

        # Filled portion
        if confidence > 0:
            filled_width = int(bar_width * confidence)
            color = self._get_confidence_color(confidence)
            self._draw_rounded_rectangle(canvas, bar_x, bar_y, filled_width, bar_height,
                                        color, -1, 10)

        # Border
        self._draw_rounded_rectangle(canvas, bar_x, bar_y, bar_width, bar_height,
                                     (100, 100, 100), 2, 10)

        # Label
        cv2.putText(canvas, "CONFIDENCE", (bar_x, bar_y - 10),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (150, 150, 150), 1, cv2.LINE_AA)

    def _draw_status_panel(self, canvas: np.ndarray, fps: float):
        """Draw status information panel"""
        panel_x = self.display_width - 300
        panel_y = 100
        panel_width = 250
        panel_height = 120

        # Semi-transparent panel
        overlay = canvas.copy()
        self._draw_rounded_rectangle(overlay, panel_x, panel_y, panel_width, panel_height,
                                    (40, 40, 60), -1, 20)
        cv2.addWeighted(overlay, 0.85, canvas, 0.15, 0, canvas)

        # FPS
        cv2.putText(canvas, f"FPS: {fps:.1f}", (panel_x + 20, panel_y + 40),
                   cv2.FONT_HERSHEY_DUPLEX, 0.8, (100, 255, 100), 2, cv2.LINE_AA)

        # Status indicator
        cv2.circle(canvas, (panel_x + 30, panel_y + 70), 8, (0, 255, 0), -1)
        cv2.putText(canvas, "LIVE", (panel_x + 50, panel_y + 77),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.7, (100, 255, 100), 2, cv2.LINE_AA)

    def _draw_footer(self, canvas: np.ndarray, action: Optional[str]):
        """Draw footer with action color indicator"""
        footer_height = 50
        footer_y = self.display_height - footer_height

        # Dark gradient
        gradient = self._create_gradient(self.display_width, footer_height,
                                        (15, 15, 30), (30, 30, 50))
        canvas[footer_y:self.display_height, :] = gradient

        # Action color strip
        if action:
            color = self._get_color_for_action(action)
            cv2.rectangle(canvas, (0, footer_y), (10, self.display_height), color, -1)

        # Instructions
        text = "Press 'Q' or ESC to quit"
        cv2.putText(canvas, text, (20, footer_y + 32),
                   cv2.FONT_HERSHEY_SIMPLEX, 0.6, (150, 150, 150), 1, cv2.LINE_AA)

    def _draw_rounded_rectangle(self, img: np.ndarray, x: int, y: int, w: int, h: int,
                                color: Tuple[int, int, int], thickness: int, radius: int):
        """Draw rectangle with rounded corners"""
        if thickness < 0:  # Filled
            cv2.rectangle(img, (x + radius, y), (x + w - radius, y + h), color, -1)
            cv2.rectangle(img, (x, y + radius), (x + w, y + h - radius), color, -1)
            cv2.circle(img, (x + radius, y + radius), radius, color, -1)
            cv2.circle(img, (x + w - radius, y + radius), radius, color, -1)
            cv2.circle(img, (x + radius, y + h - radius), radius, color, -1)
            cv2.circle(img, (x + w - radius, y + h - radius), radius, color, -1)
        else:  # Border only
            # Top and bottom
            cv2.line(img, (x + radius, y), (x + w - radius, y), color, thickness)
            cv2.line(img, (x + radius, y + h), (x + w - radius, y + h), color, thickness)
            # Left and right
            cv2.line(img, (x, y + radius), (x, y + h - radius), color, thickness)
            cv2.line(img, (x + w, y + radius), (x + w, y + h - radius), color, thickness)
            # Corners
            cv2.ellipse(img, (x + radius, y + radius), (radius, radius), 180, 0, 90, color, thickness)
            cv2.ellipse(img, (x + w - radius, y + radius), (radius, radius), 270, 0, 90, color, thickness)
            cv2.ellipse(img, (x + radius, y + h - radius), (radius, radius), 90, 0, 90, color, thickness)
            cv2.ellipse(img, (x + w - radius, y + h - radius), (radius, radius), 0, 0, 90, color, thickness)

    def _create_gradient(self, width: int, height: int,
                        color1: Tuple[int, int, int],
                        color2: Tuple[int, int, int]) -> np.ndarray:
        """Create vertical gradient"""
        gradient = np.zeros((height, width, 3), dtype=np.uint8)
        for i in range(height):
            ratio = i / height
            color = tuple(int(c1 * (1 - ratio) + c2 * ratio)
                         for c1, c2 in zip(color1, color2))
            gradient[i, :] = color
        return gradient

    def _get_color_for_action(self, action: str) -> Tuple[int, int, int]:
        """Get color for action (BGR format)"""
        color_map = {
            'backward': (0, 165, 255),   # Orange
            'down': (128, 0, 128),       # Purple
            'forward': (0, 255, 0),      # Green
            'grab': (0, 200, 255),       # Light Orange
            'left': (255, 100, 0),       # Blue
            'none': (128, 128, 128),     # Gray
            'release': (255, 255, 0),    # Cyan
            'right': (255, 0, 255),      # Magenta
            'up': (0, 255, 255),         # Yellow
        }
        return color_map.get(action.lower(), (255, 255, 255))

    def _get_confidence_color(self, confidence: float) -> Tuple[int, int, int]:
        """Get color based on confidence level"""
        if confidence < 0.5:
            return (0, 100, 255)  # Red
        elif confidence < 0.7:
            return (0, 200, 255)  # Orange
        else:
            return (0, 255, 100)  # Green

    def shutdown(self):
        """Clean shutdown"""
        self.get_logger().info('Shutting down viewer...')
        self.running = False
        rclpy.shutdown()

    def destroy_node(self):
        """Clean up resources"""
        self.running = False
        cv2.destroyAllWindows()
        super().destroy_node()


def main(args=None):
    """Main entry point"""
    rclpy.init(args=args)

    try:
        node = VideoMAEViewerNode()
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    except Exception as e:
        print(f'Error: {str(e)}')
    finally:
        cv2.destroyAllWindows()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
