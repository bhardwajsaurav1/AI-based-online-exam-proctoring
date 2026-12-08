# Automated Test & Diagnostic Suites

This folder contains all automated tests, endpoint verifications, and diagnostic suites for the AI-Based Online Exam Proctoring System.

### Test Files

1. **`test_features.py`**:
   Comprehensive unit test suite (16 tests) covering:
   - OS-level Active Foreground Window Monitor & Landed Application Logger.
   - Zero-Tolerance AI Cheating Ban Orchestrator (immediate disqualification for ChatGPT, Gemini, Claude, Perplexity, DeepSeek).
   - Multi-format Custom Question Bank Ingestion Parser (PDF, DOCX, CSV, JSON, TXT) with multi-line question preservation.
   - Live Examiner HTTP Endpoints (`/examiner/questions`, `/examiner/upload_questions`, `/examiner/toggle_custom_bank`, `/examiner/clear_custom_bank`, `/examiner/load_sample_preset`, `/examiner/download_template/<fmt>`).
   - Automated Proctoring Compatibility Audit (`/examiner/run_compatibility_test`).
   - Dynamic Question Delivery and Dynamic Total Marks Scaling.

   **Run with:**
   ```bash
   python tests/test_features.py
   ```

2. **`test_system.py`**:
   Diagnostic test suite for computer vision and audio hardware modules:
   - Database authentication adapter.
   - Dlib / OpenCV facial detection and 68-point landmark detector.
   - Head pose estimation (solvePnP).
   - Eye Aspect Ratio (EAR) blink and liveness detection.
   - Mouth and lip movement Euclidean distance tracker.
   - Object detector (COCO classes for mobile phones and laptops).

   **Run with:**
   ```bash
   python tests/test_system.py
   ```

3. **`verify_localhost.py`**:
   End-to-end integration test that boots the Flask web application in a background thread and probes all routes:
   - WebAuthn registration/login options.
   - Candidate dashboard & exam portal.
   - Active window polling endpoint (`/api/check_active_window`).

   **Run with:**
   ```bash
   python tests/verify_localhost.py
   ```
