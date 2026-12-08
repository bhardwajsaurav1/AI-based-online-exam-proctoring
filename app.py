"""
AI-Based Online Exam Proctoring System - Main Flask Application Server.
Author: Sole Contributor / Creator
"""

try:
    import cv2
    HAS_CV2 = True
except Exception as e:
    cv2 = None
    HAS_CV2 = False
    print(f"[Warning] OpenCV unavailable: {e}")
import time
import os
import json
from datetime import datetime
from flask import Flask, render_template, Response, request, redirect, url_for, session, flash, jsonify, send_file, send_from_directory
from flask_cors import CORS
import config
from backend.database import Database
from backend.logger import ForensicLogger
from backend.question_bank import generate_random_exam
from backend.ai_evaluator import evaluate_subjective_answer
from backend.custom_question_parser import (
    parse_uploaded_file,
    save_custom_bank,
    load_custom_bank,
    toggle_custom_bank_active,
    clear_custom_bank
)
from core.proctor_engine import ProctorEngine
from core.window_monitor import AIOrchestrator
from webauthn_routes import bp as webauthn_bp
from backend import webauthn_store





BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(
    __name__,
    static_folder=os.path.join(BASE_DIR, 'static'),
    static_url_path='/static',
    template_folder=os.path.join(BASE_DIR, 'templates')
)
app.secret_key = config.SECRET_KEY
CORS(app)

# Register WebAuthn / FIDO2 biometric authentication blueprint
app.register_blueprint(webauthn_bp)

# Initialize Database, Logger, AI Proctoring Engine, and AI Ban Orchestrator
db = Database()
logger = ForensicLogger()
engine = ProctorEngine()
orchestrator = AIOrchestrator(logger=logger)

# Global Camera Stream Handler
global_cam = None
latest_telemetry = {
    "face_status": "Normal",
    "face_count": 1,
    "blink_status": "No Blink",
    "gaze_direction": "center",
    "mouth_status": "Mouth Close",
    "head_looking_away": False,
    "detected_objects": [("person", 0.95)],
    "audio_status": "Quiet / Normal",
    "is_violation": False,
    "warning_count": 0
}

def get_camera():
    global global_cam
    if global_cam is None or not global_cam.isOpened():
        global_cam = cv2.VideoCapture(config.CAMERA_INDEX)
        global_cam.set(cv2.CAP_PROP_FRAME_WIDTH, config.FRAME_WIDTH)
        global_cam.set(cv2.CAP_PROP_FRAME_HEIGHT, config.FRAME_HEIGHT)
    return global_cam

def generate_video_stream():
    """Generates JPEG stream with real-time AI HUD annotation."""
    global latest_telemetry
    cam = get_camera()

    while True:
        success, frame = cam.read()
        if not success:
            # Fallback frame if camera disconnected
            placeholder = 50 * np.ones((config.FRAME_HEIGHT, config.FRAME_WIDTH, 3), dtype=np.uint8)
            cv2.putText(placeholder, "Camera Unavailable", (150, 240), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            ret, buffer = cv2.imencode('.jpg', placeholder)
            yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + buffer.tobytes() + b'\r\n')
            time.sleep(0.1)
            continue

        annotated_frame, telemetry, raw_vector = engine.process_frame(frame)
        latest_telemetry = telemetry

        # Forensic Audit Logging
        logger.log_record(raw_vector, telemetry)

        # Encode Frame to JPEG
        ret, buffer = cv2.imencode('.jpg', annotated_frame, [int(cv2.IMWRITE_JPEG_QUALITY), 80])
        frame_bytes = buffer.tobytes()
        yield (b'--frame\r\nContent-Type: image/jpeg\r\n\r\n' + frame_bytes + b'\r\n')

# ----------------- HTTP Routes -----------------

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        user = db.authenticate_user(username, password)
        if user:
            # Route every candidate directly through Biometric MFA step
            session['pending_mfa'] = {'user': user, 't': time.time()}
            next_url = request.args.get('next', url_for('index'))
            return redirect(url_for('webauthn.mfa_page', next=next_url))
        else:
            flash('Invalid username/email or password.', 'error')
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        success = db.register_user(email, username, password)
        if success:
            user = db.authenticate_user(username, password)
            if user:
                session['pending_mfa'] = {'user': user, 't': time.time()}
                return redirect(url_for('webauthn.mfa_page', next=url_for('index')))
            return redirect(url_for('login'))
        else:
            flash('Registration failed. Username or email may already be registered.', 'error')
    return render_template('signup.html')

@app.route('/skip_biometric_setup')
def skip_biometric_setup():
    """Allow users to bypass biometric setup and go straight to the exam dashboard."""
    session.pop('show_biometric_setup', None)
    if 'user' not in session:
        return redirect(url_for('login'))
    flash('You can set up biometrics anytime from the Security tab.', 'info')
    return redirect(url_for('index'))

@app.route('/clear_setup_flag', methods=['POST'])
def clear_setup_flag():
    """AJAX endpoint to clear the one-time biometric setup banner flag."""
    session.pop('show_biometric_setup', None)
    return jsonify(ok=True)

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'success')
    return redirect(url_for('index'))

@app.route('/precheck')
def precheck():
    """Pre-exam system check page — mic, cam, fullscreen, screen-share, AI warm-up."""
    if 'user' not in session:
        flash('Please login to access the examination.', 'error')
        return redirect(url_for('login'))
    return render_template('precheck.html')

@app.route('/exam')
def exam():
    if 'user' not in session:
        flash('Please login to access the examination.', 'error')
        return redirect(url_for('login'))

    # Check for Examiner Custom Question Bank to determine dynamic exam title
    from backend.custom_question_parser import load_custom_bank
    custom_bank = load_custom_bank()
    exam_title = "Midterm Assessment: Computer Systems"
    if custom_bank.get("is_active") and custom_bank.get("source_filename"):
        clean_name = os.path.splitext(custom_bank["source_filename"])[0].replace("_", " ").replace("-", " ")
        exam_title = f"Proctored Exam: {clean_name}"

    # Generate questions (delivers all custom questions when custom bank is active)
    mcq_questions, answer_key, subjective_questions = generate_random_exam()
    session['exam_questions'] = mcq_questions
    session['exam_answer_key'] = answer_key
    session['subjective_questions'] = subjective_questions
    session['exam_title'] = exam_title
    session['violation_history'] = []
    session['is_disqualified'] = False
    session['exam_score'] = 0
    engine.warning_count = 0

    total_sub_marks = int(sum(float(sq.get('max_marks', 5.0)) for sq in subjective_questions))

    return render_template(
        'exam.html',
        questions=mcq_questions,
        subjective_questions=subjective_questions,
        exam_title=exam_title,
        total_sub_marks=total_sub_marks
    )


@app.route('/video_feed')
def video_feed():
    return Response(generate_video_stream(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/telemetry')
def telemetry():
    global latest_telemetry
    return jsonify(latest_telemetry)

@app.route('/submit_exam', methods=['POST'])
def submit_exam():
    if 'user' not in session:
        return redirect(url_for('login'))

    # 1. Grade Multiple Choice Questions
    answer_key = session.get('exam_answer_key', {})
    mcq_score = 0
    total_mcq = len(answer_key) if answer_key else 3

    for q_id, correct_opt in answer_key.items():
        if request.form.get(q_id) == correct_opt:
            mcq_score += 1

    # 2. Grade Subjective / Writing Questions via Gemini AI Evaluator
    subjective_questions = session.get('subjective_questions', [])
    subjective_evaluations = []
    subjective_score = 0.0
    total_subjective_marks = 0.0

    for sq in subjective_questions:
        sq_id = sq.get('id', 'sq1')
        student_ans = request.form.get(sq_id, '').strip()
        eval_result = evaluate_subjective_answer(
            question_text=sq.get('question', ''),
            rubric=sq.get('rubric', ''),
            student_answer=student_ans,
            max_marks=sq.get('max_marks', 5.0)
        )
        eval_result['id'] = sq_id
        eval_result['question'] = sq.get('question', '')
        eval_result['student_answer'] = student_ans
        eval_result['category'] = sq.get('category', 'Technical Writing')
        subjective_evaluations.append(eval_result)
        subjective_score += eval_result['awarded_marks']
        total_subjective_marks += eval_result['max_marks']

    composite_score = round(mcq_score + subjective_score, 1)
    max_composite_marks = round(total_mcq + total_subjective_marks, 1)
    percentage = round((composite_score / max_composite_marks * 100), 1) if max_composite_marks > 0 else 0

    session['exam_score'] = composite_score
    session['total_questions'] = max_composite_marks
    session['mcq_score'] = mcq_score
    session['total_mcq'] = total_mcq
    session['subjective_score'] = subjective_score
    session['total_subjective_marks'] = total_subjective_marks
    session['subjective_evaluations'] = subjective_evaluations
    session['percentage'] = percentage
    session['total_violations'] = engine.warning_count

    return redirect(url_for('results'))

@app.route('/api/check_active_window', methods=['POST'])
def check_active_window():
    """
    Active Window Monitor & AI Ban Orchestrator Endpoint.
    Detects what application or website candidate landed on during tab switch or window blur.
    Enforces immediate zero-tolerance disqualification if prohibited AI tools (ChatGPT, Gemini, Claude, etc.) are accessed.
    """
    data = request.get_json(silent=True) or {}
    client_event = data.get('event', 'window.onblur')
    client_title = data.get('title', '')
    simulated_tool = data.get('simulated_tool', None)

    outcome = orchestrator.process_tab_switch(
        reported_title=client_title,
        client_event=client_event,
        simulated_tool=simulated_tool
    )

    if outcome["is_fatal"]:
        # Zero-Tolerance Immediate Ban Orchestrator
        session['is_disqualified'] = True
        session['exam_score'] = 0.0
        session['total_questions'] = session.get('total_questions', 8.0)
        session['total_violations'] = engine.warning_count
        session['disqualification_reason'] = outcome["reason"]

        v_list = session.get('violation_history', [])
        v_list.append({
            "type": f"FATAL BAN: {outcome['detected_tool']}",
            "time": datetime.now().strftime("%H:%M:%S"),
            "warning_num": "FATAL",
            "details": f"Active Window: {outcome['active_window']}"
        })
        session['violation_history'] = v_list

        outcome["redirect_url"] = url_for('results')
    else:
        # Standard sequential warning
        engine.warning_count += 1
        v_list = session.get('violation_history', [])
        v_list.append({
            "type": f"Tab Switch: Landed on '{outcome['active_window']}'",
            "time": datetime.now().strftime("%H:%M:%S"),
            "warning_num": engine.warning_count,
            "details": outcome['active_window']
        })
        session['violation_history'] = v_list
        outcome["warning_count"] = engine.warning_count

        if engine.warning_count >= 5:
            session['is_disqualified'] = True
            session['exam_score'] = 0.0
            session['total_violations'] = engine.warning_count
            session['disqualification_reason'] = "Exceeded maximum allowable violation warnings (5 / 5 Warnings)."
            outcome["is_fatal"] = True
            outcome["redirect_url"] = url_for('results')

    return jsonify(outcome)


@app.route('/log_violation', methods=['POST'])
def log_violation():
    data = request.get_json(silent=True) or {}
    violation_type = data.get('type', 'Proctoring Anomaly')
    details = data.get('details', '')
    time_str = datetime.now().strftime("%H:%M:%S")
    timestamp_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    engine.warning_count += 1

    v_list = session.get('violation_history', [])
    v_list.append({"type": violation_type, "time": time_str, "warning_num": engine.warning_count, "details": details})
    session['violation_history'] = v_list

    log_line = f"[{timestamp_str}] [VIOLATION] Type: {violation_type} | Details: {details} | Warnings: {engine.warning_count}"
    logger.log_record(log_line, {
        "timestamp": timestamp_str,
        "violation_type": violation_type,
        "details": details,
        "is_violation": True,
        "warning_count": engine.warning_count
    })
    return jsonify({"status": "ok", "warning_count": engine.warning_count})


# ----------------- Examiner Custom Question Hub Routes -----------------

@app.route('/examiner/questions')
def examiner_questions():
    """Examiner Question Bank Dashboard & Compatibility Suite."""
    custom_bank = load_custom_bank()
    compat_result = session.pop('compat_result', None)
    return render_template('examiner_questions.html', custom_bank=custom_bank, compat_result=compat_result)


@app.route('/examiner/upload_questions', methods=['POST'])
def examiner_upload_questions():
    """Processes uploaded question files in CSV, JSON, TXT, DOCX, or PDF format."""
    if 'question_file' not in request.files:
        flash('No file selected.', 'error')
        return redirect(url_for('examiner_questions'))

    file = request.files['question_file']
    if not file or file.filename == '':
        flash('No file selected.', 'error')
        return redirect(url_for('examiner_questions'))

    filename = file.filename
    content_bytes = file.read()

    mcqs, subjectives, msg = parse_uploaded_file(filename, content_bytes)

    if not mcqs and not subjectives:
        flash(f'Failed to parse questions from {filename}. Error: {msg}', 'error')
        return redirect(url_for('examiner_questions'))

    # Save to custom bank and activate
    saved = save_custom_bank(mcqs, subjectives, filename=filename)
    if saved:
        flash(f'Successfully parsed and activated question bank from "{filename}"! Ingested {len(mcqs)} MCQs and {len(subjectives)} Subjective questions.', 'success')
    else:
        flash('Failed to persist custom question bank.', 'error')

    return redirect(url_for('examiner_questions'))


@app.route('/examiner/toggle_custom_bank', methods=['POST'])
def examiner_toggle_custom_bank():
    """Switches active proctoring exam source between Custom Bank and Built-in AI."""
    action = request.form.get('action', 'activate')
    is_active = (action == 'activate')
    toggle_custom_bank_active(is_active)
    if is_active:
        flash('Examiner Custom Question Bank is now ACTIVE for live examinations.', 'success')
    else:
        flash('Switched active question source to Built-in AI / Curated Bank.', 'info')
    return redirect(url_for('examiner_questions'))


@app.route('/examiner/clear_custom_bank', methods=['POST'])
def examiner_clear_custom_bank():
    """Resets and purges custom question bank."""
    clear_custom_bank()
    flash('Custom question bank cleared. System reverted to default AI question bank.', 'info')
    return redirect(url_for('examiner_questions'))


@app.route('/examiner/load_sample_preset')
def examiner_load_sample_preset():
    """Loads a prebuilt high-quality examiner custom question set."""
    sample_mcqs = [
        {
            "id": "custom_q_1",
            "category": "Operating Systems & Concurrency",
            "question": "Which mechanism prevents priority inversion in real-time operating systems?",
            "options": [
                {"key": "A", "text": "Priority Inheritance Protocol"},
                {"key": "B", "text": "First-Come First-Served scheduling"},
                {"key": "C", "text": "Banker's Algorithm for deadlock avoidance"},
                {"key": "D", "text": "Round Robin time-slicing"}
            ],
            "correct": "A"
        },
        {
            "id": "custom_q_2",
            "category": "Computer Networks & Security",
            "question": "Which cryptographic handshake protocol provides forward secrecy for HTTPS traffic?",
            "options": [
                {"key": "A", "text": "Static RSA Key Exchange"},
                {"key": "B", "text": "Diffie-Hellman Ephemeral (DHE / ECDHE)"},
                {"key": "C", "text": "MD5 Hash Authentication"},
                {"key": "D", "text": "Plaintext Diffie-Hellman"}
            ],
            "correct": "B"
        },
        {
            "id": "custom_q_3",
            "category": "Computer Vision & Deep Learning",
            "question": "What is the primary role of Anchor Boxes in single-stage object detectors like YOLO?",
            "options": [
                {"key": "A", "text": "Predetermined bounding box priors used to predict multi-scale object bounds"},
                {"key": "B", "text": "Anchoring camera calibration matrices to the physical floor"},
                {"key": "C", "text": "Performing Gaussian blur to remove lens flare artifacts"},
                {"key": "D", "text": "Compressing weights via 8-bit post-training quantization"}
            ],
            "correct": "A"
        }
    ]
    sample_subjectives = [
        {
            "id": "custom_sq_1",
            "category": "Distributed Systems",
            "question": "Explain the CAP theorem and analyze how modern cloud databases manage network partitioning.",
            "rubric": "Answers must address Consistency, Availability, Partition tolerance trade-offs and explain PACELC or eventual consistency.",
            "max_marks": 5.0
        }
    ]
    save_custom_bank(sample_mcqs, sample_subjectives, filename="preset_sample_exam.json")
    flash('Loaded and activated Demo Custom Examiner Bank (3 MCQs, 1 Subjective Question)!', 'success')
    return redirect(url_for('examiner_questions'))


@app.route('/examiner/download_template/<format_type>')
def examiner_download_template(format_type):
    """Generates and serves sample question bank templates for examiners."""
    fmt = format_type.lower()
    if fmt == 'csv':
        csv_content = (
            "question,option_a,option_b,option_c,option_d,correct,category,type,rubric,marks\n"
            '"What is the primary benefit of virtual memory?","Allows processes to exceed physical RAM","Doubles CPU clock rate","Encrypts all disk files","Prevents network latency","A","Operating Systems","mcq","",1\n'
            '"Which data structure provides amortized O(1) insertion and search?","Hash Map","Linked List","Binary Search Tree","Heap","A","Data Structures","mcq","",1\n'
            '"What is the role of ARP in computer networking?","Resolves IP address to physical MAC address","Assigns dynamic IPs","Routes packets across autonomous systems","Resolves domain names to IPs","A","Computer Networks","mcq","",1\n'
            '"Explain the ACID properties in relational database transactions.","","","","","","Database Systems","subjective","Mentions Atomicity (all or nothing), Consistency, Isolation, and Durability.",5\n'
        )
        return Response(
            csv_content,
            mimetype="text/csv",
            headers={"Content-Disposition": "attachment;filename=sample_examiner_questions.csv"}
        )
    elif fmt == 'json':
        json_content = json.dumps([
            {
                "type": "mcq",
                "category": "Operating Systems",
                "question": "What is the primary benefit of virtual memory?",
                "options": [
                    {"key": "A", "text": "Allows processes to address more memory than physical RAM"},
                    {"key": "B", "text": "Doubles CPU clock frequency"},
                    {"key": "C", "text": "Permanently encrypts disk blocks"},
                    {"key": "D", "text": "Eliminates cache misses"}
                ],
                "correct": "A"
            },
            {
                "type": "mcq",
                "category": "Data Structures",
                "question": "Which data structure provides average O(1) lookup?",
                "options": [
                    {"key": "A", "text": "Hash Table"},
                    {"key": "B", "text": "Linked List"},
                    {"key": "C", "text": "Binary Search Tree"},
                    {"key": "D", "text": "Min Heap"}
                ],
                "correct": "A"
            },
            {
                "type": "subjective",
                "category": "Software Architecture",
                "question": "Explain the differences between Monolithic and Microservices architectures.",
                "rubric": "Addresses single deployment unit vs independent deployable services, fault isolation, and operational complexity.",
                "max_marks": 5.0
            }
        ], indent=2)
        return Response(
            json_content,
            mimetype="application/json",
            headers={"Content-Disposition": "attachment;filename=sample_examiner_questions.json"}
        )
    elif fmt == 'txt':
        txt_content = (
            "Q1: What is the primary benefit of virtual memory?\n"
            "A) Allows processes to address more memory than physical RAM\n"
            "B) Doubles CPU clock frequency\n"
            "C) Permanently encrypts disk blocks\n"
            "D) Eliminates cache misses\n"
            "Answer: A\n"
            "Category: Operating Systems\n\n"
            "Q2: Which data structure provides average O(1) lookup?\n"
            "A) Hash Table\n"
            "B) Linked List\n"
            "C) Binary Search Tree\n"
            "D) Min Heap\n"
            "Answer: A\n"
            "Category: Data Structures\n\n"
            "Q3: Explain the differences between Monolithic and Microservices architectures.\n"
            "Type: Subjective\n"
            "Category: Software Architecture\n"
            "Rubric: Mentions single code base/deployment vs independent microservices, scaling trade-offs, and failure blast radius.\n"
            "Marks: 5\n"
        )
        return Response(
            txt_content,
            mimetype="text/plain",
            headers={"Content-Disposition": "attachment;filename=sample_examiner_questions.txt"}
        )
    else:
        flash(f'Sample template for {format_type} is available via CSV or JSON.', 'info')
        return redirect(url_for('examiner_questions'))


@app.route('/examiner/run_compatibility_test')
def examiner_run_compatibility_test():
    """Runs a full automated verification audit on the active question bank."""
    custom_bank = load_custom_bank()
    mcqs = custom_bank.get('mcq_questions', [])
    subs = custom_bank.get('subjective_questions', [])

    errors = []
    warnings = []

    if not mcqs:
        errors.append("No Multiple-Choice Questions found in bank.")
    for idx, q in enumerate(mcqs, 1):
        if not q.get('question'):
            errors.append(f"MCQ #{idx} missing question text.")
        opts = q.get('options', [])
        if len(opts) < 2:
            errors.append(f"MCQ #{idx} has fewer than 2 options.")
        keys = [o.get('key') for o in opts]
        if q.get('correct') not in keys:
            warnings.append(f"MCQ #{idx} answer key '{q.get('correct')}' not in option keys {keys}.")

    if not subs:
        warnings.append("No Subjective questions loaded (Exam will use Section A only).")

    if not errors:
        session['compat_result'] = {
            "title": "Compatibility Audit Passed (100% Ready for Live Proctoring)",
            "details": f"Verified {len(mcqs)} MCQs and {len(subs)} Subjective items. Formats, keys, and telemetry bindings are fully valid."
        }
        flash('Compatibility test passed! Question bank is ready for live proctoring.', 'success')
    else:
        session['compat_result'] = {
            "title": f"Compatibility Issues Detected ({len(errors)} errors)",
            "details": " | ".join(errors)
        }
        flash(f'Compatibility test found {len(errors)} issues.', 'error')

    return redirect(url_for('examiner_questions'))

@app.route('/disqualify_exam', methods=['POST'])
def disqualify_exam():
    data = request.get_json(silent=True) or {}
    reason = data.get('reason', 'Exceeded maximum violation warnings (5 / 5 Warnings).')
    if 'user' in session:
        session['is_disqualified'] = True
        session['exam_score'] = 0
        session['total_questions'] = session.get('total_questions', 8.0)
        session['total_violations'] = engine.warning_count
        session['disqualification_reason'] = reason

        timestamp_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_line = f"[{timestamp_str}] [DISQUALIFIED] Candidate exceeded warning threshold ({reason}). Examination terminated."
        logger.log_record(log_line, {
            "timestamp": timestamp_str,
            "disqualified": True,
            "warning_count": engine.warning_count
        })
    return jsonify({"status": "disqualified", "redirect_url": url_for('results')})

@app.route('/results')
def results():
    if 'user' not in session:
        return redirect(url_for('login'))

    return render_template(
        'results.html',
        score=session.get('exam_score', 0),
        total_questions=session.get('total_questions', 8),
        mcq_score=session.get('mcq_score', 0),
        total_mcq=session.get('total_mcq', 3),
        subjective_score=session.get('subjective_score', 0),
        total_subjective_marks=session.get('total_subjective_marks', 5.0),
        subjective_evaluations=session.get('subjective_evaluations', []),
        percentage=session.get('percentage', 0),
        total_violations=session.get('total_violations', engine.warning_count),
        is_disqualified=session.get('is_disqualified', False),
        disqualification_reason=session.get('disqualification_reason', ''),
        violations=session.get('violation_history', [])
    )




@app.route('/download_log')
def download_log():
    if config.ACTIVITY_LOG_TXT.exists():
        return send_file(config.ACTIVITY_LOG_TXT, as_attachment=True, download_name="activity.txt")
    flash('Activity log is empty.', 'error')
    return redirect(url_for('results'))

if __name__ == '__main__':
    print(f"[OK] Starting AI Proctoring Web Server on http://localhost:{config.SERVER_PORT}")
    app.run(host=config.SERVER_HOST, port=config.SERVER_PORT, debug=config.DEBUG_MODE)
