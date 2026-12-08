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

import os
os.environ['NO_PROXY'] = 'localhost,127.0.0.1'
import threading
import time
import requests
from app import app
import config

def run_server():
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)

# Start server in thread
server_thread = threading.Thread(target=run_server, daemon=True)
server_thread.start()
time.sleep(2.5)

base_url = "http://127.0.0.1:5000"
s = requests.Session()
s.trust_env = False

print("=" * 60)
print("LIVE LOCALHOST VERIFICATION SUITE")
print("=" * 60)

# 1. Home page
r_home = s.get(f"{base_url}/")
print(f"[1] GET / -> HTTP {r_home.status_code}")
assert r_home.status_code == 200
assert "AI Proctor" in r_home.text
print("    PASS: Home page renders with Examiner Hub navigation link.")

# 2. Examiner Questions Page
r_exam = s.get(f"{base_url}/examiner/questions")
print(f"[2] GET /examiner/questions -> HTTP {r_exam.status_code}")
assert r_exam.status_code == 200
assert "Examiner Question Hub" in r_exam.text
print("    PASS: Examiner Question Hub UI loaded.")

# 3. Load Sample Preset Questions
r_preset = s.get(f"{base_url}/examiner/load_sample_preset", allow_redirects=True)
print(f"[3] GET /examiner/load_sample_preset -> HTTP {r_preset.status_code}")
assert r_preset.status_code == 200
assert "Custom Bank Active" in r_preset.text
print("    PASS: Sample preset ingested & custom bank activated.")

# 4. Run Compatibility Test
r_compat = s.get(f"{base_url}/examiner/run_compatibility_test", allow_redirects=True)
print(f"[4] GET /examiner/run_compatibility_test -> HTTP {r_compat.status_code}")
assert r_compat.status_code == 200
assert "Compatibility Audit Passed" in r_compat.text
print("    PASS: Question bank compatibility test passed 100%.")

# 5. Check Active Window API - Standard Warning (e.g. Calculator)
r_win_warn = s.post(f"{base_url}/api/check_active_window", json={"event": "window.onblur", "title": "Calculator"})
data_warn = r_win_warn.json()
print(f"[5] POST /api/check_active_window (Calculator) -> Status: {data_warn.get('status')}")
assert data_warn.get("is_fatal") == False
assert data_warn.get("action") == "issue_warning"
assert data_warn.get("active_window") == "Calculator"
print("    PASS: Non-AI window correctly issues standard warning.")

# 6. Check Active Window API - AI Cheating Instant Ban (ChatGPT)
r_win_fatal = s.post(f"{base_url}/api/check_active_window", json={
    "event": "window.onblur",
    "simulated_tool": "ChatGPT - OpenAI - Google Chrome"
})
data_fatal = r_win_fatal.json()
print(f"[6] POST /api/check_active_window (ChatGPT) -> Fatal: {data_fatal.get('is_fatal')} | Tool: {data_fatal.get('detected_tool')}")
assert data_fatal.get("is_fatal") == True
assert "ChatGPT" in data_fatal.get("detected_tool")
assert data_fatal.get("action") == "immediate_ban"
assert data_fatal.get("redirect_url") == "/results"
print("    PASS: Zero-tolerance immediate ban orchestrator triggered for ChatGPT!")

# 7. Check Active Window API - AI Cheating Instant Ban (Claude & Gemini)
for tool_title, expected in [
    ("Claude - Anthropic - Microsoft Edge", "Claude AI (Anthropic)"),
    ("Gemini - Chat with Google AI - Brave", "Google Gemini"),
    ("Perplexity AI - Search - Chrome", "Perplexity AI"),
    ("DeepSeek - Chat - Edge", "DeepSeek AI")
]:
    r_tool = s.post(f"{base_url}/api/check_active_window", json={"simulated_tool": tool_title})
    d_tool = r_tool.json()
    assert d_tool.get("is_fatal") == True
    assert d_tool.get("detected_tool") == expected
print("    PASS: Verified zero-tolerance instant bans for Claude, Gemini, Perplexity, DeepSeek.")

# 8. Check Download Templates (CSV, JSON, TXT)
r_csv = s.get(f"{base_url}/examiner/download_template/csv")
assert r_csv.status_code == 200
assert "virtual memory" in r_csv.text

r_json = s.get(f"{base_url}/examiner/download_template/json")
assert r_json.status_code == 200
assert len(r_json.json()) >= 2

r_txt = s.get(f"{base_url}/examiner/download_template/txt")
assert r_txt.status_code == 200
assert "Q1:" in r_txt.text
print("    PASS: Downloadable starter templates (CSV, JSON, TXT) generated cleanly.")

print("=" * 60)
print("ALL LOCALHOST TESTS PASSED WITH 100% SUCCESS!")
print("=" * 60)
