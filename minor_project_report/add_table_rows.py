import zipfile
import re
import os
import shutil
import xml.sax.saxutils as saxutils
import xml.etree.ElementTree as ET

doc_path = "Minor_Project_Report_ARP455_UPDATED.docx"

with zipfile.ZipFile(doc_path, 'r') as zin:
    files = {name: zin.read(name) for name in zin.namelist()}

xml = files['word/document.xml'].decode('utf-8')

def xesc(text):
    return saxutils.escape(str(text))

def make_generic_row(cells_widths_bolds, is_header=False, highlight=False):
    shd = '<w:shd w:fill="EFEFEF"/>' if is_header else ('<w:shd w:fill="F0FDF4"/>' if highlight else '')
    v_align = 'center' if is_header else 'top'
    top_bot_m = '80' if is_header else '70'
    sz = '22'
    
    tr_xml = f'<w:tr><w:trPr>{"<w:tblHeader/>" if is_header else ""}<w:cantSplit/></w:trPr>'
    for text, width, bold in cells_widths_bolds:
        b_sub = '<w:b/>' if bold else ''
        tr_xml += f'<w:tc><w:tcPr><w:tcW w:type="dxa" w:w="{width}"/>{shd}<w:tcMar><w:top w:w="{top_bot_m}" w:type="dxa"/><w:bottom w:w="{top_bot_m}" w:type="dxa"/><w:left w:w="100" w:type="dxa"/><w:right w:w="100" w:type="dxa"/></w:tcMar><w:vAlign w:val="{v_align}"/></w:tcPr><w:p><w:pPr><w:spacing w:after="0" w:line="288" w:lineRule="auto"/><w:jc w:val="left"/></w:pPr><w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/>{b_sub}<w:color w:val="000000"/><w:sz w:val="{sz}"/></w:rPr><w:t>{xesc(text)}</w:t></w:r></w:p></w:tc>'
    tr_xml += '</w:tr>'
    return tr_xml

# 1. Update Table 4.1
print("Updating Table 4.1...")
pos_t41 = xml.find('Table 4.1:', 100000)
tbl_start_41 = xml.find('<w:tbl', pos_t41)
tbl_end_41 = xml.find('</w:tbl>', tbl_start_41)

# Rows to add to Table 4.1
t41_add = (
    make_generic_row([
        ("4.3.1 Examiner Question Bank Ingestion", 2088, True),
        ("PDF/DOCX/CSV/JSON/TXT Parser + Parity Validator", 2232, False),
        ("Examiner Assessment Files, Custom Question Prompts", 2160, False),
        ("Normalized MCQ/Subj Repo, Compatibility Audit, Starter Templates", 2160, False)
    ], highlight=True) +
    make_generic_row([
        ("4.4.8 Active Window & AI Ban Orchestrator", 2088, True),
        ("Win32 API (GetForegroundWindow) + Page Visibility", 2232, False),
        ("Desktop Active Window Title, Document Focus State", 2160, False),
        ("Landed Window Title Log, Instant Disqualification Event", 2160, False)
    ], highlight=True)
)
# Insert before </w:tbl>
xml = xml[:tbl_end_41] + t41_add + xml[tbl_end_41:]
print("Table 4.1 updated!")

# 2. Update Table 5.4
print("Updating Table 5.4...")
pos_t54 = xml.find('Table 5.4:', 100000)
tbl_start_54 = xml.find('<w:tbl', pos_t54)
tbl_end_54 = xml.find('</w:tbl>', tbl_start_54)

t54_add = (
    make_generic_row([
        ("AI Cheating Tool Monitor", 1872, True),
        ("Foreground Window Title matches {ChatGPT, Gemini, Claude, Perplexity, DeepSeek}", 2448, False),
        ("Immediate Zero-Tolerance Disqualification & Exam Abort", 2160, True),
        ("UNAUTHORIZED_AI_TOOL_DISQUALIFIED", 2160, False)
    ], highlight=True) +
    make_generic_row([
        ("Active Window / Tab Switch", 1872, True),
        ("Foreground Window != Exam Portal or window.onblur event", 2448, False),
        ("Log Target Window Title + HUD Warning Beep", 2160, False),
        ("APPLICATION_WINDOW_SWITCHED", 2160, False)
    ], highlight=False)
)
xml = xml[:tbl_end_54] + t54_add + xml[tbl_end_54:]
print("Table 5.4 updated!")

# 3. Update Table 6.2
print("Updating Table 6.2...")
pos_t62 = xml.find('Table 6.2:', 100000)
tbl_start_62 = xml.find('<w:tbl', pos_t62)
tbl_end_62 = xml.find('</w:tbl>', tbl_start_62)

t62_add = (
    make_generic_row([
        ("Active Window & AI Cheating Interception", 1656, True),
        ("Visual shoulder check (unreliable)", 1656, False),
        ("Not included (camera only)", 1728, False),
        ("Browser lock-down only (no OS title logging)", 1800, False),
        ("Win32 Foreground Window Title Tracking + Zero-Tolerance AI Cheating Ban Orchestrator", 1800, True)
    ], highlight=True) +
    make_generic_row([
        ("Examiner Question Bank Ingestion", 1656, True),
        ("Manual paper exam distribution", 1656, False),
        ("Not included", 1728, False),
        ("LMS-dependent static exam forms", 1800, False),
        ("Universal Ingestion (PDF, DOCX, CSV, JSON, TXT) + Automated Compatibility Audit + Dynamic Scoring", 1800, True)
    ], highlight=True)
)
xml = xml[:tbl_end_62] + t62_add + xml[tbl_end_62:]
print("Table 6.2 updated!")

# Validate XML
files['word/document.xml'] = xml.encode('utf-8')
ET.fromstring(files['word/document.xml'])
print("Validation passed: All XML is completely well-formed!")

# Save docx
with zipfile.ZipFile(doc_path, 'w', compression=zipfile.ZIP_DEFLATED) as zout:
    for name, content in files.items():
        zout.writestr(name, content)

# Copy to artifact
artifact_dir = r"C:\Users\NAVNEET GUGLANI\.gemini\antigravity\brain\1160d1d9-2843-41ca-be37-fb6fe266ccf5"
artifact_out = os.path.join(artifact_dir, "Minor_Project_Report_ARP455_FINAL.docx")
shutil.copy2(doc_path, artifact_out)
print("Saved final document and artifact successfully!")
