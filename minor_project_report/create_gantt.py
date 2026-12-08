import os
import subprocess
from playwright.sync_api import sync_playwright

html_content = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>Figure 5.2: Project Implementation Schedule (Gantt Chart)</title>
<style>
  * {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
  }
  body {
    width: 1306px;
    height: 775px;
    background-color: #ffffff;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    padding: 16px 20px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    color: #1e293b;
    overflow: hidden;
  }
  .card {
    border: 1.5px solid #cbd5e1;
    border-radius: 10px;
    background: #ffffff;
    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
    padding: 12px 14px 10px 14px;
    flex-grow: 1;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
  }
  .table-header {
    display: grid;
    grid-template-columns: 340px 85px repeat(14, 1fr);
    background: #f1f5f9;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 7px 0;
    font-size: 11.5px;
    font-weight: 700;
    color: #0f172a;
    text-align: center;
    align-items: center;
  }
  .table-header .th-task {
    text-align: left;
    padding-left: 14px;
  }
  .table-header .th-status {
    text-align: center;
    color: #15803d;
  }
  .grid-container {
    display: flex;
    flex-direction: column;
    gap: 3.5px;
    margin-top: 4px;
    flex-grow: 1;
    justify-content: space-around;
  }
  .row {
    display: grid;
    grid-template-columns: 340px 85px repeat(14, 1fr);
    align-items: center;
    font-size: 11.2px;
    padding: 2px 0;
    border-bottom: 1px solid #f1f5f9;
  }
  .row:last-child {
    border-bottom: none;
  }
  .task-name {
    padding-left: 14px;
    color: #334155;
    font-weight: 600;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .task-status {
    text-align: center;
  }
  .badge-done {
    display: inline-block;
    background: #dcfce7;
    color: #15803d;
    font-weight: 700;
    font-size: 10px;
    padding: 2px 7px;
    border-radius: 12px;
    border: 1px solid #86efac;
    letter-spacing: 0.3px;
  }
  .timeline-cell {
    position: relative;
    height: 26px;
    display: flex;
    align-items: center;
    justify-content: center;
    border-right: 1px dashed #e2e8f0;
  }
  .timeline-cell:last-child {
    border-right: none;
  }
  .bar-container {
    grid-column: span 14;
    display: grid;
    grid-template-columns: repeat(14, 1fr);
    height: 26px;
    align-items: center;
    position: relative;
    background: repeating-linear-gradient(
      90deg,
      transparent,
      transparent calc(100% / 14 - 1px),
      #f1f5f9 calc(100% / 14 - 1px),
      #f1f5f9 calc(100% / 14)
    );
  }
  .bar {
    height: 21px;
    border-radius: 5px;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 10px;
    font-weight: 700;
    color: #ffffff;
    box-shadow: 0 2px 4px rgba(0, 0, 0, 0.12);
    position: relative;
    z-index: 2;
    transition: all 0.2s;
    letter-spacing: 0.2px;
  }
  .bar .check {
    margin-left: 4px;
    font-size: 10.5px;
  }
  .diamond {
    position: absolute;
    width: 14px;
    height: 14px;
    background: #dc2626;
    transform: rotate(45deg);
    top: 6px;
    z-index: 5;
    box-shadow: 0 0 4px rgba(220, 38, 38, 0.6);
  }
  .diamond.green {
    background: #16a34a;
    box-shadow: 0 0 5px rgba(22, 163, 74, 0.7);
  }

  /* Bar colors */
  .c-blue { background: linear-gradient(135deg, #2563eb, #1d4ed8); }
  .c-teal { background: linear-gradient(135deg, #0284c7, #0369a1); }
  .c-cyan { background: linear-gradient(135deg, #0d9488, #0f766e); }
  .c-purple { background: linear-gradient(135deg, #7c3aed, #6d28d9); }
  .c-orange { background: linear-gradient(135deg, #ea580c, #c2410c); }
  .c-green { background: linear-gradient(135deg, #16a34a, #15803d); }
  .c-navy { background: linear-gradient(135deg, #334155, #1e293b); }

  /* Footer & Legend */
  .footer {
    display: flex;
    align-items: center;
    justify-content: space-between;
    background: #f8fafc;
    border-top: 1px solid #e2e8f0;
    padding: 8px 12px;
    border-radius: 0 0 8px 8px;
    margin-top: 4px;
  }
  .legend-items {
    display: flex;
    flex-wrap: wrap;
    gap: 12px;
    align-items: center;
  }
  .legend-item {
    display: flex;
    align-items: center;
    gap: 5px;
    font-size: 10.5px;
    font-weight: 600;
    color: #475569;
  }
  .legend-box {
    width: 14px;
    height: 10px;
    border-radius: 2px;
  }
  .legend-diamond {
    width: 9px;
    height: 9px;
    background: #dc2626;
    transform: rotate(45deg);
  }
  .legend-status {
    display: flex;
    align-items: center;
    gap: 6px;
    background: #f0fdf4;
    border: 1px solid #86efac;
    padding: 3px 10px;
    border-radius: 14px;
    font-size: 11px;
    font-weight: 700;
    color: #166534;
  }
</style>
</head>
<body>

<div class="card">
  <!-- Table Header -->
  <div class="table-header">
    <div class="th-task">Task / Work Breakdown Structure (WBS)</div>
    <div class="th-status">Status</div>
    <div>W1</div><div>W2</div><div>W3</div><div>W4</div><div>W5</div><div>W6</div>
    <div>W7</div><div>W8</div><div>W9</div><div>W10</div><div>W11</div><div>W12</div><div>W13</div><div>W14</div>
  </div>

  <!-- Rows -->
  <div class="grid-container">

    <!-- Row 1 -->
    <div class="row">
      <div class="task-name">Requirements &amp; Architecture Design</div>
      <div class="task-status"><span class="badge-done">✓ DONE</span></div>
      <div class="bar-container">
        <div class="bar c-blue" style="grid-column: 1 / span 2; margin: 0 3px;">W1 - W2 <span class="check">✓</span></div>
      </div>
    </div>

    <!-- Row 2 -->
    <div class="row">
      <div class="task-name">Face Presence &amp; Dlib Landmark Detector</div>
      <div class="task-status"><span class="badge-done">✓ DONE</span></div>
      <div class="bar-container">
        <div class="bar c-teal" style="grid-column: 3 / span 2; margin: 0 3px;">W3 - W4 <span class="check">✓</span></div>
      </div>
    </div>

    <!-- Row 3 -->
    <div class="row">
      <div class="task-name">Eye Gaze &amp; EAR Liveness/Blink Module</div>
      <div class="task-status"><span class="badge-done">✓ DONE</span></div>
      <div class="bar-container">
        <div class="bar c-teal" style="grid-column: 4 / span 2; margin: 0 3px;">W4 - W5 <span class="check">✓</span></div>
      </div>
    </div>

    <!-- Row 4 -->
    <div class="row">
      <div class="task-name">Head Pose (solvePnP) &amp; Mouth/Speech Tracking</div>
      <div class="task-status"><span class="badge-done">✓ DONE</span></div>
      <div class="bar-container">
        <div class="bar c-teal" style="grid-column: 5 / span 2; margin: 0 3px;">W5 - W6 <span class="check">✓</span></div>
      </div>
    </div>

    <!-- Row 5 -->
    <div class="row">
      <div class="task-name">Prohibited Object Detection (YOLOv3-Tiny)</div>
      <div class="task-status"><span class="badge-done">✓ DONE</span></div>
      <div class="bar-container">
        <div class="bar c-teal" style="grid-column: 6 / span 2; margin: 0 3px;">W6 - W7 <span class="check">✓</span></div>
        <div class="diamond" style="left: calc((7 / 14) * 100% - 7px);" title="Milestone 1: Vision Pipeline Complete"></div>
      </div>
    </div>

    <!-- Row 6 -->
    <div class="row">
      <div class="task-name">Acoustic Noise &amp; Speech Surveillance</div>
      <div class="task-status"><span class="badge-done">✓ DONE</span></div>
      <div class="bar-container">
        <div class="bar c-cyan" style="grid-column: 7 / span 1; margin: 0 3px;">W7 <span class="check">✓</span></div>
      </div>
    </div>

    <!-- Row 7 -->
    <div class="row">
      <div class="task-name">Candidate Authentication &amp; Database Adapters</div>
      <div class="task-status"><span class="badge-done">✓ DONE</span></div>
      <div class="bar-container">
        <div class="bar c-purple" style="grid-column: 7 / span 2; margin: 0 3px;">W7 - W8 <span class="check">✓</span></div>
      </div>
    </div>

    <!-- Row 8 -->
    <div class="row">
      <div class="task-name">Forensic Activity Logger (activity.txt / JSON)</div>
      <div class="task-status"><span class="badge-done">✓ DONE</span></div>
      <div class="bar-container">
        <div class="bar c-purple" style="grid-column: 8 / span 2; margin: 0 3px;">W8 - W9 <span class="check">✓</span></div>
      </div>
    </div>

    <!-- Row 9 -->
    <div class="row">
      <div class="task-name">Flask Application Server &amp; Live Video Feed</div>
      <div class="task-status"><span class="badge-done">✓ DONE</span></div>
      <div class="bar-container">
        <div class="bar c-orange" style="grid-column: 9 / span 2; margin: 0 3px;">W9 - W10 <span class="check">✓</span></div>
      </div>
    </div>

    <!-- Row 10 -->
    <div class="row">
      <div class="task-name">Exam Portal, Real-Time HUD &amp; Auditory Alerts</div>
      <div class="task-status"><span class="badge-done">✓ DONE</span></div>
      <div class="bar-container">
        <div class="bar c-orange" style="grid-column: 10 / span 2; margin: 0 3px;">W10 - W11 <span class="check">✓</span></div>
        <div class="diamond" style="left: calc((11 / 14) * 100% - 7px);" title="Milestone 2: Integrated System Working"></div>
      </div>
    </div>

    <!-- Row 11 -->
    <div class="row">
      <div class="task-name">Diagnostic &amp; Multi-Modal Unit Testing</div>
      <div class="task-status"><span class="badge-done">✓ DONE</span></div>
      <div class="bar-container">
        <div class="bar c-green" style="grid-column: 11 / span 2; margin: 0 3px;">W11 - W12 <span class="check">✓</span></div>
      </div>
    </div>

    <!-- Row 12 -->
    <div class="row">
      <div class="task-name">Performance Optimization &amp; Threshold Tuning</div>
      <div class="task-status"><span class="badge-done">✓ DONE</span></div>
      <div class="bar-container">
        <div class="bar c-green" style="grid-column: 12 / span 2; margin: 0 3px;">W12 - W13 <span class="check">✓</span></div>
      </div>
    </div>

    <!-- Row 13 -->
    <div class="row">
      <div class="task-name">Documentation, Model Setup &amp; Delivery</div>
      <div class="task-status"><span class="badge-done">✓ DONE</span></div>
      <div class="bar-container">
        <div class="bar c-navy" style="grid-column: 13 / span 2; margin: 0 3px;">W13 - W14 <span class="check">✓</span></div>
        <div class="diamond green" style="left: calc((14 / 14) * 100% - 9px);" title="Final Milestone: Project Delivered"></div>
      </div>
    </div>

  </div>

  <!-- Footer / Legend -->
  <div class="footer">
    <div class="legend-items">
      <div class="legend-item"><div class="legend-box c-blue"></div> Planning &amp; Design</div>
      <div class="legend-item"><div class="legend-box c-teal"></div> Vision AI Engines</div>
      <div class="legend-item"><div class="legend-box c-cyan"></div> Audio Surveillance</div>
      <div class="legend-item"><div class="legend-box c-purple"></div> Backend &amp; DB</div>
      <div class="legend-item"><div class="legend-box c-orange"></div> Web Portal &amp; HUD</div>
      <div class="legend-item"><div class="legend-box c-green"></div> Testing &amp; Tuning</div>
      <div class="legend-item"><div class="legend-box c-navy"></div> Delivery</div>
      <div class="legend-item"><div class="legend-diamond"></div> Milestone Reached</div>
    </div>
    <div class="legend-status">
      <span>●</span> All 13 Tasks Completed [100% DONE ✓]
    </div>
  </div>
</div>

</body>
</html>
"""

with open("report_images/fig_5_2_gantt_done.html", "w", encoding="utf-8") as f:
    f.write(html_content)

print("Saved fig_5_2_gantt_done.html")

# Render screenshot with playwright
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 1306, "height": 775}, device_scale_factor=2)
    page.goto(f"file:///{os.path.abspath('report_images/fig_5_2_gantt_done.html')}")
    page.wait_for_timeout(500)
    page.screenshot(path="report_images/fig_5_2_gantt_done.png")
    browser.close()

print("Rendered fig_5_2_gantt_done.png successfully!")
