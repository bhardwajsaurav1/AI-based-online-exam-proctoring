"""
Examiner Custom Question Bank Parser & Compatibility Engine.
Supports ingestion, validation, and normalization of examiner question sets
across multiple file formats: JSON, CSV, TXT, DOCX, and PDF.
"""

import os
import re
import csv
import json
import io
import tempfile
from typing import Tuple, List, Dict, Any

# Standard Question Bank Persistence Path with /tmp serverless fallback
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ACTIVE_BANK_FILE = os.path.join(BASE_DIR, "backend", "active_custom_bank.json")
TEMP_BANK_FILE = os.path.join(tempfile.gettempdir(), "active_custom_bank.json")
_MEMORY_BANK = None


def clean_text(s: Any) -> str:
    """Helper to clean and normalize string text."""
    if s is None:
        return ""
    return str(s).strip()


def parse_json_questions(content_bytes: bytes) -> Tuple[List[Dict], List[Dict], str]:
    """Parses JSON content into MCQs and Subjective questions."""
    raw = json.loads(content_bytes.decode("utf-8-sig", errors="replace"))
    mcqs = []
    subjectives = []

    items = []
    if isinstance(raw, list):
        items = raw
    elif isinstance(raw, dict):
        if "questions" in raw and isinstance(raw["questions"], list):
            items = raw["questions"]
        elif "mcq_questions" in raw or "subjective_questions" in raw:
            for q in raw.get("mcq_questions", []):
                q["type"] = "mcq"
                items.append(q)
            for sq in raw.get("subjective_questions", []):
                sq["type"] = "subjective"
                items.append(sq)
        else:
            items = [raw]

    for item in items:
        q_type = str(item.get("type", "")).lower()
        question_text = clean_text(item.get("question") or item.get("prompt") or item.get("title"))
        category = clean_text(item.get("category") or item.get("subject") or "Examiner Custom")

        if not question_text:
            continue

        # Check if Subjective
        if q_type in ["subjective", "descriptive", "essay", "short_answer"] or ("rubric" in item and "options" not in item):
            subjectives.append({
                "id": f"custom_sq_{len(subjectives) + 1}",
                "category": category,
                "question": question_text,
                "rubric": clean_text(item.get("rubric", "Evaluate technical accuracy, clarity, and conceptual depth.")),
                "max_marks": float(item.get("max_marks", item.get("marks", 5.0)))
            })
        else:
            # Parse MCQ options
            raw_opts = item.get("options", [])
            options = []
            if isinstance(raw_opts, list):
                for idx, opt in enumerate(raw_opts):
                    key = chr(ord('A') + idx)
                    if isinstance(opt, dict):
                        k = clean_text(opt.get("key", key)).upper()
                        t = clean_text(opt.get("text", opt.get("option", "")))
                        options.append({"key": k, "text": t})
                    else:
                        options.append({"key": key, "text": clean_text(opt)})
            elif isinstance(raw_opts, dict):
                for k, v in raw_opts.items():
                    options.append({"key": str(k).upper(), "text": clean_text(v)})

            # Fallback options if missing
            while len(options) < 4:
                k = chr(ord('A') + len(options))
                options.append({"key": k, "text": f"Option {k}"})

            correct = clean_text(item.get("correct") or item.get("answer") or item.get("key") or "A").upper()
            if correct not in [o["key"] for o in options]:
                correct = options[0]["key"]

            mcqs.append({
                "id": f"custom_q_{len(mcqs) + 1}",
                "category": category,
                "question": question_text,
                "options": options[:4],
                "correct": correct
            })

    return mcqs, subjectives, "JSON Question Bank parsed successfully."


def parse_csv_questions(content_bytes: bytes) -> Tuple[List[Dict], List[Dict], str]:
    """Parses CSV formatted questions."""
    text = content_bytes.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    mcqs = []
    subjectives = []

    for row in reader:
        # Normalize column keys
        norm = {k.strip().lower().replace(" ", "_"): clean_text(v) for k, v in row.items() if k}

        question_text = norm.get("question") or norm.get("prompt") or norm.get("q") or norm.get("question_text", "")
        if not question_text:
            continue

        category = norm.get("category") or norm.get("subject") or norm.get("topic") or "Examiner Custom"
        q_type = norm.get("type", "").lower()

        opt_a = norm.get("option_a") or norm.get("a") or norm.get("opt_a", "")
        opt_b = norm.get("option_b") or norm.get("b") or norm.get("opt_b", "")
        opt_c = norm.get("option_c") or norm.get("c") or norm.get("opt_c", "")
        opt_d = norm.get("option_d") or norm.get("d") or norm.get("opt_d", "")

        is_subjective = q_type in ["subjective", "descriptive", "essay"] or (not opt_a and not opt_b)

        if is_subjective:
            rubric = norm.get("rubric") or norm.get("guide") or "Evaluate technical accuracy, clarity, and conceptual depth."
            marks = float(norm.get("marks") or norm.get("max_marks") or 5.0)
            subjectives.append({
                "id": f"custom_sq_{len(subjectives) + 1}",
                "category": category,
                "question": question_text,
                "rubric": rubric,
                "max_marks": marks
            })
        else:
            options = [
                {"key": "A", "text": opt_a or "Option A"},
                {"key": "B", "text": opt_b or "Option B"},
                {"key": "C", "text": opt_c or "Option C"},
                {"key": "D", "text": opt_d or "Option D"},
            ]
            correct = (norm.get("correct") or norm.get("answer") or norm.get("key") or "A").strip().upper()
            if correct not in ["A", "B", "C", "D"]:
                correct = "A"

            mcqs.append({
                "id": f"custom_q_{len(mcqs) + 1}",
                "category": category,
                "question": question_text,
                "options": options,
                "correct": correct
            })

    return mcqs, subjectives, "CSV Question Bank parsed successfully."


def parse_text_stream(raw_text: str) -> Tuple[List[Dict], List[Dict], str]:
    """
    Parses plain text blocks into MCQs and Subjective questions.
    Works for TXT files as well as extracted text from DOCX and PDF.
    Preserves multi-line wrapped questions and options.
    """
    mcqs = []
    subjectives = []

    # Split into question blocks: Questions typically start with Q1:, 1., Question 1:, etc.
    blocks = re.split(r'(?:\r?\n)+(?=(?:Q(?:uestion)?\s*\d+[\.:\)]|\d+[\.:\)]))', raw_text.strip())

    for block in blocks:
        block_text = block.strip()
        if not block_text:
            continue

        # Extract Question Text (everything up until option A, Rubric, Type, or Answer)
        q_text_match = re.search(
            r'^(?:Q(?:uestion)?\s*\d+[\.:\)\s]*|\d+[\.:\)\s]+)?(.*?)(?=\n\s*(?:[A-D][\.\)\:\s]|Type:|Rubric:|Category:|Subject:|Answer:|Ans:|Key:|\Z))',
            block_text,
            re.DOTALL | re.IGNORECASE
        )
        if q_text_match and q_text_match.group(1).strip():
            question_title = " ".join(q_text_match.group(1).strip().split())
        else:
            lines = [line.strip() for line in block_text.splitlines() if line.strip()]
            if not lines:
                continue
            first_line = lines[0]
            q_match = re.match(r'^(?:Q(?:uestion)?\s*\d+[\.:\)\s]*|\d+[\.:\)\s]+)(.*)', first_line, re.IGNORECASE)
            question_title = q_match.group(1).strip() if q_match else first_line
        
        # Check for Category / Subject
        cat_match = re.search(r'(?:Category|Subject|Topic)\s*:\s*([^\n\r]+)', block_text, re.IGNORECASE)
        category = cat_match.group(1).strip() if cat_match else "Examiner Custom"

        # Check if explicitly Subjective or Rubric specified
        sub_type_match = re.search(r'Type\s*:\s*(Subjective|Descriptive|Essay)', block_text, re.IGNORECASE)
        rubric_match = re.search(r'Rubric\s*:\s*([^\n\r]+)', block_text, re.IGNORECASE)
        marks_match = re.search(r'(?:Marks|Points|Score)\s*:\s*(\d+(?:\.\d+)?)', block_text, re.IGNORECASE)

        # Extract Options A, B, C, D (supporting multi-line option text)
        def extract_option(key_char, next_chars):
            patt = rf'(?:^|\n)\s*{key_char}[\.\)\:\s]\s*(.*?)(?=\n\s*(?:[{"".join(next_chars)}][\.\)\:\s]|Answer:|Ans:|Key:|Rubric:|Category:|Type:|\Z))'
            m = re.search(patt, block_text, re.DOTALL | re.IGNORECASE)
            if m and m.group(1).strip():
                return " ".join(m.group(1).strip().split())
            m_single = re.search(rf'(?:^|\n)\s*{key_char}[\.\)\:\s]\s*([^\n]+)', block_text, re.IGNORECASE)
            return m_single.group(1).strip() if m_single else ""

        opt_a_text = extract_option("A", ["B", "C", "D"])
        opt_b_text = extract_option("B", ["C", "D"])
        opt_c_text = extract_option("C", ["D"])
        opt_d_text = extract_option("D", [])

        # Extract Answer / Key
        ans_match = re.search(r'(?:Answer|Correct|Key|Ans)[\s\.:=\-\(\[]*([A-D])\b', block_text, re.IGNORECASE)

        if sub_type_match or (rubric_match and not opt_a_text):
            rubric = rubric_match.group(1).strip() if rubric_match else "Evaluate technical depth, accuracy, and clear reasoning."
            max_marks = float(marks_match.group(1)) if marks_match else 5.0
            subjectives.append({
                "id": f"custom_sq_{len(subjectives) + 1}",
                "category": category,
                "question": question_title,
                "rubric": rubric,
                "max_marks": max_marks
            })
        elif opt_a_text and opt_b_text:
            options = [
                {"key": "A", "text": opt_a_text},
                {"key": "B", "text": opt_b_text},
                {"key": "C", "text": opt_c_text or "Option C"},
                {"key": "D", "text": opt_d_text or "Option D"}
            ]
            correct = ans_match.group(1).upper() if ans_match else "A"
            mcqs.append({
                "id": f"custom_q_{len(mcqs) + 1}",
                "category": category,
                "question": question_title,
                "options": options,
                "correct": correct
            })
        else:
            # Fallback if no options detected: treat as subjective question
            subjectives.append({
                "id": f"custom_sq_{len(subjectives) + 1}",
                "category": category,
                "question": question_title,
                "rubric": "Evaluate technical understanding and clarity.",
                "max_marks": 5.0
            })

    return mcqs, subjectives, "Text stream parsed successfully."


def parse_docx_questions(file_path_or_bytes) -> Tuple[List[Dict], List[Dict], str]:
    """Extracts text from DOCX document and parses into questions."""
    raw_text = ""
    try:
        import docx2txt
        if isinstance(file_path_or_bytes, bytes):
            # Save temporary file for docx2txt
            import tempfile
            with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp:
                tmp.write(file_path_or_bytes)
                tmp_path = tmp.name
            try:
                raw_text = docx2txt.process(tmp_path)
            finally:
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
        else:
            raw_text = docx2txt.process(file_path_or_bytes)
    except Exception as e:
        # Fallback via zipfile extraction of word/document.xml
        try:
            import zipfile
            import xml.etree.ElementTree as ET
            docx_zip = zipfile.ZipFile(io.BytesIO(file_path_or_bytes) if isinstance(file_path_or_bytes, bytes) else file_path_or_bytes)
            xml_content = docx_zip.read('word/document.xml')
            tree = ET.fromstring(xml_content)
            paragraphs = []
            for node in tree.iter():
                if node.tag.endswith('}p'):
                    texts = [t.text for t in node.iter() if t.tag.endswith('}t') and t.text]
                    if texts:
                        paragraphs.append("".join(texts))
            raw_text = "\n\n".join(paragraphs)
        except Exception as fallback_e:
            return [], [], f"Failed to extract DOCX: {e} | Fallback: {fallback_e}"

    return parse_text_stream(raw_text)


def parse_pdf_questions(file_path_or_bytes) -> Tuple[List[Dict], List[Dict], str]:
    """Extracts text from PDF document and parses into questions."""
    raw_text = ""
    try:
        from pypdf import PdfReader
        stream = io.BytesIO(file_path_or_bytes) if isinstance(file_path_or_bytes, bytes) else file_path_or_bytes
        reader = PdfReader(stream)
        pages_text = []
        for page in reader.pages:
            t = page.extract_text()
            if t:
                pages_text.append(t)
        raw_text = "\n\n".join(pages_text)
    except Exception as e:
        # Try PyPDF2 fallback
        try:
            import PyPDF2
            stream = io.BytesIO(file_path_or_bytes) if isinstance(file_path_or_bytes, bytes) else file_path_or_bytes
            reader = PyPDF2.PdfReader(stream)
            pages_text = [p.extract_text() for p in reader.pages if p.extract_text()]
            raw_text = "\n\n".join(pages_text)
        except Exception as fallback_e:
            return [], [], f"Failed to extract PDF: {e} | Fallback: {fallback_e}"

    return parse_text_stream(raw_text)


def parse_uploaded_file(filename: str, content_bytes: bytes) -> Tuple[List[Dict], List[Dict], str]:
    """
    Primary dispatcher: Ingests any supported file (CSV, JSON, TXT, DOCX, PDF)
    and returns (mcqs, subjectives, message).
    """
    ext = os.path.splitext(filename)[1].lower()

    if ext == ".json":
        return parse_json_questions(content_bytes)
    elif ext == ".csv":
        return parse_csv_questions(content_bytes)
    elif ext in [".txt", ".text"]:
        return parse_text_stream(content_bytes.decode("utf-8-sig", errors="replace"))
    elif ext in [".docx", ".doc"]:
        return parse_docx_questions(content_bytes)
    elif ext == ".pdf":
        return parse_pdf_questions(content_bytes)
    else:
        return [], [], f"Unsupported file extension '{ext}'. Supported formats: .csv, .json, .txt, .docx, .pdf"


# ---------------- Bank Persistence & Activation ----------------

def save_custom_bank(mcqs: List[Dict], subjectives: List[Dict], filename: str = "custom_upload") -> bool:
    """Saves the examiner questions to active_custom_bank.json (with /tmp & memory fallback)."""
    global _MEMORY_BANK
    payload = {
        "is_active": True,
        "source_filename": filename,
        "total_mcqs": len(mcqs),
        "total_subjective": len(subjectives),
        "mcq_questions": mcqs,
        "subjective_questions": subjectives
    }
    _MEMORY_BANK = payload
    # Attempt local file write, fallback to /tmp
    for path in [ACTIVE_BANK_FILE, TEMP_BANK_FILE]:
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2)
            return True
        except Exception:
            continue
    return True


def load_custom_bank() -> Dict[str, Any]:
    """Loads current custom bank state from memory, /tmp, or disk."""
    global _MEMORY_BANK
    if _MEMORY_BANK is not None:
        return _MEMORY_BANK

    for path in [TEMP_BANK_FILE, ACTIVE_BANK_FILE]:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    _MEMORY_BANK = json.load(f)
                    return _MEMORY_BANK
            except Exception:
                continue

    return {
        "is_active": False,
        "source_filename": None,
        "total_mcqs": 0,
        "total_subjective": 0,
        "mcq_questions": [],
        "subjective_questions": []
    }


def toggle_custom_bank_active(active: bool) -> bool:
    """Toggles active state of the custom question bank."""
    global _MEMORY_BANK
    bank = load_custom_bank()
    bank["is_active"] = active
    _MEMORY_BANK = bank
    for path in [ACTIVE_BANK_FILE, TEMP_BANK_FILE]:
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(bank, f, indent=2)
            return True
        except Exception:
            continue
    return True


def clear_custom_bank() -> bool:
    """Clears uploaded custom questions and reverts to default."""
    global _MEMORY_BANK
    _MEMORY_BANK = None
    for path in [ACTIVE_BANK_FILE, TEMP_BANK_FILE]:
        if os.path.exists(path):
            try:
                os.remove(path)
            except Exception:
                pass
    return True
