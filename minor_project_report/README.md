# Minor Project Report & Documentation Assets

This folder centralizes all documents, diagrams, and generation scripts for the **Minor Project Report (Course Code: ARP455)** on the **AI-Based Online Exam Proctoring System**.

---

### Project Documents

- **`Minor_Project_Report_ARP455_UPDATED.docx`**:
  The complete, authoritative, and finalized project report document containing:
  - Updated **Table 2.1** in descending chronological order (2026, 2025, 2023, 2021, 2019, 2017, 2016, 2015).
  - Updated **Figure 5.2** (Gantt Chart) with all 13 tasks marked `[100% DONE ✓]`.
  - Updated **Figure 5.1** (System Methodology Flowchart) incorporating Examiner Question Ingestion, Active Window AI Cheating Interception, and Dynamic AI Scoring.
  - Full documentation of **Feature 1** (Active Foreground Window Monitor & Zero-Tolerance AI Cheating Ban Orchestrator) and **Feature 2** (Examiner Multi-Format Question Bank Ingestion & Compatibility Engine) across Chapters 1, 4, 5, and 6.
- **`Minor_Project_Report_ARP455_FINAL.docx`**: Previous submission milestone copy.
- **`Minor_Project_Report_ARP455_UPDATED_PRE_UPDATE.docx`**: Safe pre-update archive.
- **`Updated_Methodology_AI_Exam_Proctoring_System.html`**: The vector SVG/HTML source for Figure 5.1.
- **`Updated_Methodology_AI_Exam_Proctoring_System.pdf`**: Standalone PDF export of the methodology flowchart.
- **`Gantt_Chart_AI_Exam_Proctoring_System.pdf`**: Standalone PDF export of the project implementation Gantt chart.

---

### Scripts Used to Edit and Generate the Report

- **`build_updated_report.py`**:
  Master python script that decompresses the Word `.docx` archive, updates Table 2.1 in descending chronological order, inserts technical subsections for the new features (Sections 1.3, 4.3.1, 4.4.8, 4.6, 5.1, 5.5 Algorithms 8 & 9, and Section 6.1), injects high-DPI figures, validates XML well-formedness, and recompiles the `.docx`.

- **`add_table_rows.py`**:
  Python utility that adds synchronized rows for the new features into **Table 4.1** (Module Architecture), **Table 5.4** (Anomaly Taxonomy & Decision Thresholds), and **Table 6.2** (Architectural Comparative Analysis).

- **`create_gantt.py`**:
  Generates `report_images/fig_5_2_gantt_done.png` at high DPI (2612x1550) with all 13 tasks marked completed.

- **`render_flowchart.py`**:
  Uses headless Chromium (Playwright) to capture `Updated_Methodology_AI_Exam_Proctoring_System.html` at 1840x3160 px for Figure 5.1.

- **`report_images/`**:
  Directory containing all high-resolution figures embedded into the project report.
