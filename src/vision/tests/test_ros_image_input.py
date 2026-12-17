from types import SimpleNamespace
from unittest.mock import Mock

import cv2
import numpy as np
import rclpy
from cv_bridge import CvBridge

from vision import vision_node


def test_ros_color_image_keeps_its_header_and_expires(monkeypatch):
    detect = Mock(return_value=[])
    runtime = SimpleNamespace(
        models=[], device='cpu', imgsz=512, thresholds={}, conf=0.35,
        observation_store=None, detect_objects=detect, colors={}, cv2=cv2,
        model_path='test-model', RecoveringCamera=Mock(),
    )
    monkeypatch.setattr(vision_node.VisionNode, '_load_runtime', lambda node: runtime)
    clock = Mock(return_value=0.0)
    monkeypatch.setattr(vision_node, 'monotonic', clock)

    rclpy.init(args=['--ros-args', '-p', 'camera_image_topic:=/test/color/image_raw'])
    node = None
    try:
        node = vision_node.VisionNode()
        node._image_pub = Mock()
        node._annotated_pub = Mock()
        node._detections_pub = Mock()
        assert node.get_parameter('camera_image_topic').value == '/test/color/image_raw'
        runtime.RecoveringCamera.assert_not_called()

        rgb = np.zeros((5, 8, 3), dtype=np.uint8)
        rgb[0, 0] = [255, 0, 0]
        message = CvBridge().cv2_to_imgmsg(rgb, encoding='rgb8')
        message.header.frame_id = 'color_optical_frame'
        message.header.stamp.sec = 42
        message.header.stamp.nanosec = 123
        node._receive_image(message)
        node._capture_and_publish_frame()
        node._process_frame()

        for publisher in (node._image_pub, node._annotated_pub, node._detections_pub):
            assert publisher.publish.call_args.args[0].header == message.header
        assert node._detections_pub.publish.call_args.args[0].frame_valid
        np.testing.assert_array_equal(detect.call_args.args[0][0, 0], [0, 0, 255])

        clock.return_value = 2.0
        node._process_frame()
        batch = node._detections_pub.publish.call_args.args[0]
        assert not batch.frame_valid
        assert batch.header.frame_id == message.header.frame_id
        assert (batch.image_width, batch.image_height) == (8, 5)
        detect.assert_called_once()

        message.header.stamp.sec = 43
        node._receive_image(message)
        node._capture_and_publish_frame()
        node._process_frame()
        batch = node._detections_pub.publish.call_args.args[0]
        assert batch.frame_valid and batch.header.stamp.sec == 43
    finally:
        if node is not None:
            node.destroy_node()
        rclpy.shutdown()
