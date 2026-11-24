"""
Active Window & AI Cheating Tool Monitor with Instant Ban Orchestrator.
Monitors foreground window titles and candidate navigation in real-time.
Triggers immediate disqualification if prohibited AI tools (ChatGPT, Gemini, Claude, etc.) are accessed.
"""

import sys
import os
import re
import time
from datetime import datetime

# Prohibited AI & Cheating Platforms (keyword -> display name)
PROHIBITED_AI_TOOLS = {
    # Generative AI Assistants
    "chatgpt": "ChatGPT (OpenAI)",
    "chat.openai": "ChatGPT (OpenAI)",
    "openai": "OpenAI Platform",
    "claude": "Claude AI (Anthropic)",
    "anthropic": "Anthropic Claude",
    "gemini": "Google Gemini",
    "gemini.google": "Google Gemini",
    "bard.google": "Google Bard / Gemini",
    "perplexity": "Perplexity AI",
    "copilot": "Microsoft Copilot / GitHub Copilot",
    "deepseek": "DeepSeek AI",
    "blackbox": "Blackbox AI",
    "poe.com": "Poe AI",
    "phind": "Phind AI Developer Search",
    "qwen": "Qwen AI",
    "mistral": "Mistral AI",
    "meta ai": "Meta AI",
    "pi.ai": "Pi AI Assistant",
    "huggingchat": "HuggingChat AI",
    # Academic Dishonesty / Homework Solvers
    "chegg": "Chegg Homework Solver",
    "course hero": "Course Hero",
    "coursehero": "Course Hero",
    "brainly": "Brainly Homework Solver",
    "quizlet": "Quizlet Solution Bank",
    "symbolab": "Symbolab Calculator",
    "photomath": "Photomath Solution Engine",
    "mathway": "Mathway Solver"
}

# Known Safe / Exam Window keywords
SAFE_EXAM_KEYWORDS = [
    "ai proctor", "examination", "midterm assessment", "localhost:5000", "127.0.0.1:5000"
]


def get_foreground_window_title() -> str:
    """
    Retrieves the exact title of the currently active foreground window on Windows OS.
    Returns empty string if unable to capture or running on non-Windows.
    """
    if sys.platform == "win32":
        try:
            import ctypes
            user32 = ctypes.windll.user32
            hwnd = user32.GetForegroundWindow()
            if hwnd:
                length = user32.GetWindowTextLengthW(hwnd)
                if length > 0:
                    buffer = ctypes.create_unicode_buffer(length + 1)
                    user32.GetWindowTextW(hwnd, buffer, length + 1)
                    return buffer.value.strip()
        except Exception as e:
            pass
    return ""


def analyze_window(window_title: str) -> dict:
    """
    Inspects a window title string to determine if it belongs to a prohibited AI tool.
    Returns dictionary with detection details and fatal status.
    """
    if not window_title:
        return {
            "window_title": "External Application / Desktop",
            "is_fatal": False,
            "detected_tool": None,
            "category": "Generic Tab Switch",
            "reason": "Candidate unfocused examination window."
        }

    title_lower = window_title.lower()

    # Check if window is actually the exam itself
    for safe in SAFE_EXAM_KEYWORDS:
        if safe in title_lower:
            return {
                "window_title": window_title,
                "is_fatal": False,
                "detected_tool": None,
                "category": "Exam Window",
                "reason": "Exam window focused."
            }

    # Match against prohibited AI tools
    for keyword, tool_name in PROHIBITED_AI_TOOLS.items():
        if keyword in title_lower:
            return {
                "window_title": window_title,
                "is_fatal": True,
                "detected_tool": tool_name,
                "category": "Prohibited AI Cheating Tool",
                "reason": f"Fatal Academic Dishonesty: Unauthorized AI assistance tool detected ('{tool_name}') in active window: '{window_title}'"
            }

    # If non-AI application (e.g., File Explorer, Notepad, Settings, Calculator, Desktop)
    return {
        "window_title": window_title,
        "is_fatal": False,
        "detected_tool": None,
        "category": "External Application",
        "reason": f"Candidate navigated away to: '{window_title}'"
    }


class AIOrchestrator:
    """
    Orchestrates real-time navigation policy enforcement:
    - Normal tab switches trigger sequential warnings up to threshold (5).
    - Landing on Prohibited AI tools triggers immediate zero-tolerance ban & exam termination.
    """

    def __init__(self, logger=None):
        self.logger = logger

    def process_tab_switch(self, reported_title: str = "", client_event: str = "window.onblur", simulated_tool: str = None) -> dict:
        """
        Processes a tab switch or blur event, inspects active window, and orchestrates outcome.
        """
        # Determine active window: check system foreground window, client report, or simulation
        system_title = get_foreground_window_title()
        
        target_title = simulated_tool or system_title or reported_title
        if not target_title:
            target_title = "External Tab / Application"

        analysis = analyze_window(target_title)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        if analysis["is_fatal"]:
            log_line = (
                f"[{timestamp}] [FATAL CHEATING ENFORCED] Prohibited AI Tool Detected: "
                f"'{analysis['detected_tool']}' (Window: '{analysis['window_title']}'). "
                f"Immediate Exam Termination and Disqualification Enforced."
            )
            telemetry = {
                "timestamp": timestamp,
                "is_violation": True,
                "is_fatal": True,
                "violation_type": f"FATAL BAN: {analysis['detected_tool']}",
                "detected_tool": analysis["detected_tool"],
                "active_window": analysis["window_title"],
                "disqualified": True
            }
            if self.logger:
                self.logger.log_record(log_line, telemetry)

            return {
                "status": "fatal_disqualified",
                "is_fatal": True,
                "action": "immediate_ban",
                "active_window": analysis["window_title"],
                "detected_tool": analysis["detected_tool"],
                "reason": analysis["reason"],
                "timestamp": timestamp
            }
        else:
            log_line = (
                f"[{timestamp}] [TAB SWITCH] Candidate navigated away to: '{analysis['window_title']}' "
                f"(Event: {client_event})."
            )
            telemetry = {
                "timestamp": timestamp,
                "is_violation": True,
                "is_fatal": False,
                "violation_type": f"Tab Switch: Landed on '{analysis['window_title']}'",
                "active_window": analysis["window_title"],
                "disqualified": False
            }
            if self.logger:
                self.logger.log_record(log_line, telemetry)

            return {
                "status": "warning",
                "is_fatal": False,
                "action": "issue_warning",
                "active_window": analysis["window_title"],
                "detected_tool": None,
                "reason": analysis["reason"],
                "timestamp": timestamp
            }
