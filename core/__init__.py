"""
Core AI & Computer Vision Proctoring Modules.
Author: Sole Contributor / Creator
"""
from .face_detector import FaceDetector
from .eye_tracker import EyeGazeTracker
from .blink_detector import BlinkDetector
from .head_pose import HeadPoseEstimator
from .mouth_tracker import MouthTracker
from .object_detector import ObjectDetector
from .audio_monitor import AudioMonitor
from .proctor_engine import ProctorEngine
from .window_monitor import AIOrchestrator, get_foreground_window_title, analyze_window

__all__ = [
    "FaceDetector",
    "EyeGazeTracker",
    "BlinkDetector",
    "HeadPoseEstimator",
    "MouthTracker",
    "ObjectDetector",
    "AudioMonitor",
    "ProctorEngine",
    "AIOrchestrator",
    "get_foreground_window_title",
    "analyze_window"
]
