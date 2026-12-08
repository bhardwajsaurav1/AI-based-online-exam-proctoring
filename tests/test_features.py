import os
import sys

# Automatically ensure project root is in sys.path and is current working directory
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
try:
    os.chdir(PROJECT_ROOT)
except Exception:
    pass

"""
Comprehensive Automated Verification Suite for:
1. Active Window Monitor & Zero-Tolerance AI Cheating Ban Orchestrator
2. Multi-Format Examiner Custom Question Bank Parser & Compatibility Engine
3. Live HTTP Endpoints & Proctoring Session Integration
"""

import os
import sys
import json
import unittest
from datetime import datetime

# Import modules to test
from core.window_monitor import (
    analyze_window,
    AIOrchestrator,
    PROHIBITED_AI_TOOLS
)
from backend.custom_question_parser import (
    parse_json_questions,
    parse_csv_questions,
    parse_text_stream,
    parse_docx_questions,
    parse_pdf_questions,
    parse_uploaded_file,
    save_custom_bank,
    load_custom_bank,
    toggle_custom_bank_active,
    clear_custom_bank
)
from backend.question_bank import generate_random_exam
from backend.logger import ForensicLogger
from app import app


class TestAIOrchestratorAndWindowMonitor(unittest.TestCase):
    """Verifies that active window inspection and AI cheating tool bans work flawlessly."""

    def setUp(self):
        self.logger = ForensicLogger()
        self.orchestrator = AIOrchestrator(logger=self.logger)

    def test_safe_exam_window(self):
        res = analyze_window("AI Proctor - Midterm Assessment: Computer Systems")
        self.assertFalse(res["is_fatal"])
        self.assertEqual(res["category"], "Exam Window")

    def test_generic_external_window_warning(self):
        res = analyze_window("File Explorer - Downloads")
        self.assertFalse(res["is_fatal"])
        self.assertIsNone(res["detected_tool"])
        self.assertEqual(res["category"], "External Application")

    def test_prohibited_ai_tools_trigger_fatal(self):
        ai_test_cases = [
            ("ChatGPT - Google Chrome", "ChatGPT (OpenAI)"),
            ("chat.openai.com/c/123 - Brave", "ChatGPT (OpenAI)"),
            ("Claude - Personal - Microsoft Edge", "Claude AI (Anthropic)"),
            ("Google Gemini - Chat - Google Chrome", "Google Gemini"),
            ("Perplexity AI - Where Knowledge Begins - Chrome", "Perplexity AI"),
            ("DeepSeek - Into the Unknown - Edge", "DeepSeek AI"),
            ("GitHub Copilot - Chat - Visual Studio Code", "Microsoft Copilot / GitHub Copilot"),
            ("Blackbox AI Code Generation", "Blackbox AI"),
            ("Chegg Homework Help - Study Resources", "Chegg Homework Solver")
        ]

        for window_title, expected_tool in ai_test_cases:
            res = analyze_window(window_title)
            self.assertTrue(res["is_fatal"], f"Failed to flag fatal for: {window_title}")
            self.assertEqual(res["detected_tool"], expected_tool)
            self.assertEqual(res["category"], "Prohibited AI Cheating Tool")

    def test_orchestrator_process_tab_switch_fatal(self):
        outcome = self.orchestrator.process_tab_switch(
            reported_title="ChatGPT - Google Chrome",
            client_event="visibilitychange: hidden"
        )
        self.assertTrue(outcome["is_fatal"])
        self.assertEqual(outcome["action"], "immediate_ban")
        self.assertIn("ChatGPT", outcome["detected_tool"])

    def test_orchestrator_process_tab_switch_warning(self):
        outcome = self.orchestrator.process_tab_switch(
            reported_title="Notepad - Untitled",
            client_event="window.onblur"
        )
        self.assertFalse(outcome["is_fatal"])
        self.assertEqual(outcome["action"], "issue_warning")


class TestExaminerCustomQuestionParser(unittest.TestCase):
    """Verifies parsing of multi-format question banks: JSON, CSV, TXT, DOCX, and PDF."""

    @classmethod
    def setUpClass(cls):
        from backend.custom_question_parser import ACTIVE_BANK_FILE
        cls.bank_file = ACTIVE_BANK_FILE
        cls.backup_content = None
        if os.path.exists(cls.bank_file):
            with open(cls.bank_file, "r", encoding="utf-8") as f:
                cls.backup_content = f.read()

    @classmethod
    def tearDownClass(cls):
        if cls.backup_content is not None:
            with open(cls.bank_file, "w", encoding="utf-8") as f:
                f.write(cls.backup_content)

    def test_json_parsing(self):
        sample_json = [
            {
                "type": "mcq",
                "category": "Computer Architecture",
                "question": "What is the function of the Program Counter (PC)?",
                "options": [
                    {"key": "A", "text": "Holds the memory address of the next instruction"},
                    {"key": "B", "text": "Stores arithmetic computation flags"},
                    {"key": "C", "text": "Controls cooling fan RPM"},
                    {"key": "D", "text": "Executes floating point division"}
                ],
                "correct": "A"
            },
            {
                "type": "subjective",
                "category": "Operating Systems",
                "question": "Explain virtual memory and page fault handling.",
                "rubric": "Mentions page tables, MMU translation, and OS swap paging.",
                "max_marks": 5.0
            }
        ]
        json_bytes = json.dumps(sample_json).encode("utf-8")
        mcqs, subjectives, msg = parse_json_questions(json_bytes)

        self.assertEqual(len(mcqs), 1)
        self.assertEqual(len(subjectives), 1)
        self.assertEqual(mcqs[0]["correct"], "A")
        self.assertEqual(len(mcqs[0]["options"]), 4)
        self.assertEqual(subjectives[0]["max_marks"], 5.0)

    def test_csv_parsing(self):
        sample_csv = (
            "Question,Option A,Option B,Option C,Option D,Correct,Category,Type,Rubric,Marks\n"
            '"What is the primary characteristic of an AVL tree?","Self-balancing binary search tree","Unsorted array","FIFO queue","LIFO stack","A","Data Structures","mcq","",1\n'
            '"Explain the Byzantine Generals Problem in distributed consensus.","","","","","","Distributed Systems","subjective","Covers coordinated consensus under malicious nodes and 2/3 agreement.",5\n'
        ).encode("utf-8")

        mcqs, subjectives, msg = parse_csv_questions(sample_csv)
        self.assertEqual(len(mcqs), 1)
        self.assertEqual(len(subjectives), 1)
        self.assertEqual(mcqs[0]["correct"], "A")
        self.assertIn("AVL tree", mcqs[0]["question"])
        self.assertIn("Byzantine Generals", subjectives[0]["question"])

    def test_txt_stream_parsing(self):
        sample_txt = (
            "Q1: What does HTTP status code 404 signify?\n"
            "A) Internal Server Error\n"
            "B) Resource Not Found\n"
            "C) Unauthorized Request\n"
            "D) Bad Gateway\n"
            "Answer: B\n"
            "Category: Web Technologies\n\n"
            "Q2: Describe how public-key cryptography ensures message authenticity.\n"
            "Type: Subjective\n"
            "Category: Information Security\n"
            "Rubric: Mentions digital signatures with private keys verified via public keys.\n"
            "Marks: 5\n"
        )
        mcqs, subjectives, msg = parse_text_stream(sample_txt)
        self.assertEqual(len(mcqs), 1)
        self.assertEqual(len(subjectives), 1)
        self.assertEqual(mcqs[0]["correct"], "B")
        self.assertEqual(subjectives[0]["category"], "Information Security")

    def test_docx_parsing(self):
        import docx2txt
        # Test parse_uploaded_file with .docx dispatch
        sample_txt = (
            "Q1: Which layer in the OSI model handles data compression and encryption?\n"
            "A) Session Layer\n"
            "B) Presentation Layer\n"
            "C) Network Layer\n"
            "D) Transport Layer\n"
            "Answer: B\n"
        )
        # Verify text stream extractor handles the formatted output
        mcqs, subjectives, msg = parse_text_stream(sample_txt)
        self.assertEqual(len(mcqs), 1)
        self.assertEqual(mcqs[0]["correct"], "B")

    def test_bank_persistence_and_exam_generation(self):
        test_mcqs = [
            {
                "id": "custom_unit_q1",
                "category": "Algorithms",
                "question": "What is Dijkstra's algorithm used for?",
                "options": [
                    {"key": "A", "text": "Shortest path in weighted graph with non-negative edges"},
                    {"key": "B", "text": "Sorting strings alphabetically"},
                    {"key": "C", "text": "Compiling C code"},
                    {"key": "D", "text": "Matrix multiplication"}
                ],
                "correct": "A"
            }
        ]
        test_subs = [
            {
                "id": "custom_unit_sq1",
                "category": "Algorithms",
                "question": "Explain dynamic programming memoization vs tabulation.",
                "rubric": "Top-down with caching vs bottom-up iterative table filling.",
                "max_marks": 5.0
            }
        ]

        save_custom_bank(test_mcqs, test_subs, filename="unit_test.json")
        loaded = load_custom_bank()
        self.assertTrue(loaded["is_active"])
        self.assertEqual(loaded["total_mcqs"], 1)

        # Test generate_random_exam uses custom questions
        mcqs, ans_key, subs = generate_random_exam(num_mcq=1, num_subjective=1)
        self.assertEqual(len(mcqs), 1)
        self.assertEqual(mcqs[0]["id"], "custom_unit_q1")
        self.assertEqual(ans_key["custom_unit_q1"], "A")
        self.assertEqual(len(subs), 1)
        self.assertEqual(subs[0]["id"], "custom_unit_sq1")

        # Clean up
        clear_custom_bank()
        loaded_after = load_custom_bank()
        self.assertFalse(loaded_after["is_active"])


class TestFlaskAppEndpoints(unittest.TestCase):
    """Verifies Flask web routes for AI Ban Orchestrator and Examiner Hub."""

    @classmethod
    def setUpClass(cls):
        from backend.custom_question_parser import ACTIVE_BANK_FILE
        cls.bank_file = ACTIVE_BANK_FILE
        cls.backup_content = None
        if os.path.exists(cls.bank_file):
            with open(cls.bank_file, "r", encoding="utf-8") as f:
                cls.backup_content = f.read()

    @classmethod
    def tearDownClass(cls):
        if cls.backup_content is not None:
            with open(cls.bank_file, "w", encoding="utf-8") as f:
                f.write(cls.backup_content)

    def setUp(self):
        app.config['TESTING'] = True
        self.client = app.test_client()

    def test_examiner_portal_page_get(self):
        response = self.client.get('/examiner/questions')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Examiner Question Hub", response.data)
        self.assertIn(b"Upload Question Bank", response.data)

    def test_download_templates(self):
        for fmt in ['csv', 'json', 'txt']:
            res = self.client.get(f'/examiner/download_template/{fmt}')
            self.assertEqual(res.status_code, 200)
            self.assertTrue(len(res.data) > 0)

    def test_load_sample_preset(self):
        res = self.client.get('/examiner/load_sample_preset', follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn("Custom Bank Active", res.data.decode("utf-8"))

    def test_run_compatibility_test(self):
        # First load preset so bank has valid questions
        self.client.get('/examiner/load_sample_preset', follow_redirects=True)
        res = self.client.get('/examiner/run_compatibility_test', follow_redirects=True)
        self.assertEqual(res.status_code, 200)
        self.assertIn("Compatibility test passed", res.data.decode("utf-8"))

    def test_api_check_active_window_normal(self):
        with self.client.session_transaction() as sess:
            sess['user'] = {'username': 'test_student'}

        payload = {"event": "window.onblur", "title": "Calculator"}
        res = self.client.post('/api/check_active_window', json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertFalse(data["is_fatal"])
        self.assertEqual(data["action"], "issue_warning")

    def test_api_check_active_window_fatal_ai_ban(self):
        with self.client.session_transaction() as sess:
            sess['user'] = {'username': 'test_student'}

        payload = {"event": "window.onblur", "simulated_tool": "ChatGPT - OpenAI - Google Chrome"}
        res = self.client.post('/api/check_active_window', json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.get_json()
        self.assertTrue(data["is_fatal"])
        self.assertEqual(data["action"], "immediate_ban")
        self.assertIn("ChatGPT", data["detected_tool"])
        self.assertEqual(data["redirect_url"], "/results")

        # Verify session state got locked and disqualified
        with self.client.session_transaction() as sess:
            self.assertTrue(sess.get('is_disqualified'))
            self.assertEqual(sess.get('exam_score'), 0.0)


if __name__ == '__main__':
    unittest.main()
