"""Self-contained 3D glassmorphic HTML/CSS/JS dashboard UI with live SVG graphics."""

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Video Automation MCP — 3D Studio Dashboard</title>
  <style>
    :root {
      --bg: #050811;
      --bg-2: #0a1020;
      --panel: rgba(15, 23, 42, 0.72);
      --panel-2: rgba(23, 34, 59, 0.78);
      --border: rgba(148, 163, 184, 0.16);
      --border-glow: rgba(99, 102, 241, 0.45);
      --text: #f1f5f9;
      --muted: #94a3b8;
      --accent: #3b82f6;
      --cyan: #06b6d4;
      --purple: #a855f7;
      --green: #22c55e;
      --amber: #f59e0b;
      --red: #ef4444;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: radial-gradient(circle at 15% 15%, #131c3a 0%, var(--bg) 55%),
                  radial-gradient(circle at 85% 80%, #1b1035 0%, var(--bg) 50%);
      color: var(--text);
      line-height: 1.45;
      min-height: 100vh;
      overflow-x: hidden;
      position: relative;
    }

    /* 3D Perspective Grid & Ambient Orbs */
    .bg-3d-grid {
      position: fixed;
      inset: 0;
      pointer-events: none;
      z-index: 0;
      background-image:
        linear-gradient(to right, rgba(59, 130, 246, 0.06) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(59, 130, 246, 0.06) 1px, transparent 1px);
      background-size: 48px 48px;
      transform: perspective(600px) rotateX(45deg) scale(1.6) translateY(-10%);
      transform-origin: center top;
      mask-image: linear-gradient(to bottom, rgba(0,0,0,0.45), transparent 80%);
      animation: gridScroll 14s linear infinite;
    }
    @keyframes gridScroll {
      0% { background-position: 0 0; }
      100% { background-position: 0 48px; }
    }
    @keyframes floatCube {
      0%, 100% { transform: translateY(0px) rotate(0deg); }
      50% { transform: translateY(-4px) rotate(3deg); }
    }
    @keyframes fadeUpIn {
      from { opacity: 0; transform: translateY(10px) scale(0.985); }
      to { opacity: 1; transform: translateY(0) scale(1); }
    }
    @keyframes shimmerSweep {
      0% { background-position: -200% 0; }
      100% { background-position: 200% 0; }
    }
    .cube-logo { animation: floatCube 4.5s ease-in-out infinite; }
    .shimmer-bar {
      background: linear-gradient(90deg, #3b82f6 0%, #06b6d4 40%, #a855f7 60%, #3b82f6 100%);
      background-size: 200% 100%;
      animation: shimmerSweep 2.2s linear infinite;
    }
    .orb {
      position: fixed;
      border-radius: 50%;
      filter: blur(80px);
      opacity: 0.28;
      pointer-events: none;
      z-index: 0;
      animation: floatOrb 12s ease-in-out infinite alternate;
    }
    .orb-1 { width: 380px; height: 380px; background: #3b82f6; top: -120px; left: -80px; }
    .orb-2 { width: 420px; height: 420px; background: #a855f7; bottom: -140px; right: -80px; animation-delay: -5s; }
    .orb-3 { width: 260px; height: 260px; background: #06b6d4; top: 40%; left: 55%; animation-delay: -9s; }
    @keyframes floatOrb {
      0% { transform: translate(0, 0) scale(1); }
      100% { transform: translate(30px, -25px) scale(1.12); }
    }

    header {
      position: sticky;
      top: 0;
      z-index: 20;
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 14px 28px;
      background: rgba(8, 13, 28, 0.82);
      backdrop-filter: blur(20px);
      border-bottom: 1px solid var(--border);
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.45);
    }
    .brand { display: flex; align-items: center; gap: 14px; font-weight: 800; font-size: 18px; letter-spacing: -0.02em; }
    .brand-title {
      background: linear-gradient(135deg, #ffffff 0%, #93c5fd 55%, #c084fc 100%);
      -webkit-background-clip: text;
      -webkit-text-fill-color: transparent;
    }
    .live-pill {
      display: inline-flex; align-items: center; gap: 7px;
      padding: 4px 12px; border-radius: 999px; font-size: 11px; font-weight: 700; letter-spacing: 0.06em;
      background: rgba(34, 197, 94, 0.14); color: var(--green);
      border: 1px solid rgba(34, 197, 94, 0.4);
      box-shadow: 0 0 16px rgba(34, 197, 94, 0.25);
    }
    .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--green); animation: pulse 1.6s infinite; }
    @keyframes pulse { 0%, 100% { opacity: 1; transform: scale(1); } 50% { opacity: 0.35; transform: scale(0.8); } }

    nav { display: flex; gap: 8px; }
    .tab-btn {
      background: rgba(255, 255, 255, 0.03);
      color: var(--muted);
      border: 1px solid var(--border);
      padding: 8px 16px;
      border-radius: 10px;
      cursor: pointer;
      font-weight: 600;
      font-size: 13px;
      transition: all 0.2s ease;
    }
    .tab-btn:hover { color: var(--text); border-color: var(--border-glow); transform: translateY(-1px); }
    .tab-btn.active {
      background: linear-gradient(135deg, rgba(59, 130, 246, 0.28), rgba(168, 85, 247, 0.24));
      color: #fff;
      border-color: rgba(96, 165, 250, 0.55);
      box-shadow: 0 6px 20px rgba(59, 130, 246, 0.25);
    }

    main {
      position: relative;
      z-index: 1;
      max-width: 1380px;
      margin: 0 auto;
      padding: 22px 26px 56px;
    }

    /* 3D Hero Studio Banner */
    .hero-3d {
      display: grid;
      grid-template-columns: 1.35fr 1fr;
      gap: 18px;
      margin-bottom: 20px;
      padding: 20px 24px;
      border-radius: 18px;
      background: linear-gradient(135deg, rgba(20, 32, 64, 0.86), rgba(15, 23, 42, 0.78));
      border: 1px solid rgba(148, 163, 184, 0.22);
      box-shadow:
        0 20px 45px rgba(0, 0, 0, 0.5),
        inset 0 1px 0 rgba(255, 255, 255, 0.14);
      backdrop-filter: blur(18px);
      align-items: center;
    }
    @media (max-width: 960px) { .hero-3d { grid-template-columns: 1fr; } }
    .hero-title { font-size: 21px; font-weight: 800; margin: 0 0 6px; letter-spacing: -0.02em; }
    .hero-sub { font-size: 13px; color: var(--muted); margin: 0 0 14px; }
    .pipeline-flow {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      align-items: center;
    }
    .flow-node {
      padding: 6px 11px;
      border-radius: 10px;
      font-size: 11px;
      font-weight: 700;
      background: rgba(15, 23, 42, 0.85);
      border: 1px solid var(--border);
      color: var(--muted);
      box-shadow: 0 4px 10px rgba(0, 0, 0, 0.3);
      transition: all 0.25s ease;
    }
    .flow-node.active {
      color: #fff;
      border-color: rgba(56, 189, 248, 0.75);
      background: linear-gradient(135deg, rgba(59, 130, 246, 0.35), rgba(6, 182, 212, 0.28));
      box-shadow: 0 0 18px rgba(56, 189, 248, 0.35);
      transform: translateY(-2px);
    }
    .flow-arrow { color: rgba(148, 163, 184, 0.45); font-size: 12px; }

    .hero-graphics {
      display: flex;
      align-items: center;
      justify-content: flex-end;
      gap: 18px;
    }
    .donut-wrap {
      display: flex;
      align-items: center;
      gap: 14px;
      padding: 10px 14px;
      border-radius: 14px;
      background: rgba(8, 13, 28, 0.65);
      border: 1px solid var(--border);
      box-shadow: inset 0 1px 0 rgba(255,255,255,0.08);
    }
    .donut-legend { font-size: 11px; color: var(--muted); display: flex; flex-direction: column; gap: 3px; }
    .leg-row { display: flex; align-items: center; gap: 6px; }
    .leg-dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }

    /* 3D KPI Cards */
    .kpis {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
      gap: 14px;
      margin-bottom: 20px;
      perspective: 1100px;
    }
    .kpi {
      background: linear-gradient(160deg, rgba(30, 41, 70, 0.75), rgba(13, 20, 38, 0.85));
      border: 1px solid var(--border);
      border-radius: 16px;
      padding: 15px 18px;
      box-shadow:
        0 14px 28px rgba(0, 0, 0, 0.38),
        inset 0 1px 0 rgba(255, 255, 255, 0.12);
      backdrop-filter: blur(14px);
      transform-style: preserve-3d;
      transition: transform 0.25s ease, box-shadow 0.25s ease, border-color 0.25s ease;
    }
    .kpi:hover {
      transform: translateY(-4px) rotateX(4deg) rotateY(-3deg);
      border-color: rgba(96, 165, 250, 0.55);
      box-shadow: 0 22px 38px rgba(15, 23, 42, 0.65), 0 0 24px rgba(59, 130, 246, 0.2);
    }
    .kpi-label { font-size: 11px; color: var(--muted); text-transform: uppercase; letter-spacing: 0.06em; font-weight: 700; }
    .kpi-val {
      font-size: 28px; font-weight: 800; margin-top: 6px;
      background: linear-gradient(180deg, #ffffff 0%, #cbd5e1 100%);
      -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    }

    .grid-2 { display: grid; grid-template-columns: 1.55fr 1fr; gap: 18px; }
    @media (max-width: 980px) { .grid-2 { grid-template-columns: 1fr; } }

    /* 3D Glass Cards */
    .card {
      background: var(--panel);
      border: 1px solid var(--border);
      border-radius: 16px;
      overflow: hidden;
      backdrop-filter: blur(16px);
      box-shadow:
        0 18px 40px rgba(0, 0, 0, 0.45),
        inset 0 1px 0 rgba(255, 255, 255, 0.1);
      animation: fadeUpIn 0.4s ease both;
      transition: border-color 0.2s ease, box-shadow 0.2s ease;
    }
    .card:hover {
      border-color: rgba(96, 165, 250, 0.3);
    }
    .card-head {
      display: flex; justify-content: space-between; align-items: center;
      padding: 13px 18px;
      border-bottom: 1px solid var(--border);
      background: rgba(255, 255, 255, 0.02);
      font-weight: 700; font-size: 14px;
    }
    .card-body { padding: 16px 18px; }

    table { width: 100%; border-collapse: collapse; font-size: 13px; }
    th, td { text-align: left; padding: 11px 8px; border-bottom: 1px solid rgba(148, 163, 184, 0.1); }
    th { color: var(--muted); font-weight: 700; font-size: 11px; text-transform: uppercase; letter-spacing: 0.04em; }
    tr.clickable { transition: background 0.15s ease; }
    tr.clickable:hover { background: rgba(59, 130, 246, 0.1); cursor: pointer; }

    .badge {
      display: inline-block; padding: 3px 9px; border-radius: 999px; font-size: 10px; font-weight: 700;
      text-transform: uppercase; letter-spacing: 0.05em;
    }
    .b-draft { background: rgba(148,163,184,0.18); color: var(--muted); }
    .b-rendering { background: rgba(59,130,246,0.22); color: #60a5fa; box-shadow: 0 0 12px rgba(59,130,246,0.25); }
    .b-ready_for_review { background: rgba(168,85,247,0.22); color: #c084fc; }
    .b-paused { background: rgba(6,182,212,0.22); color: #22d3ee; }
    .b-cancelled { background: rgba(148,163,184,0.22); color: #cbd5e1; }
    .b-pending_approval { background: rgba(245,158,11,0.22); color: #fbbf24; }
    .b-approved, .b-published { background: rgba(34,197,94,0.22); color: #4ade80; }
    .b-rejected, .b-failed { background: rgba(239,68,68,0.22); color: #f87171; }

    .activity-list { max-height: 500px; overflow-y: auto; display: flex; flex-direction: column; gap: 9px; }
    .act-item {
      background: var(--panel-2);
      border: 1px solid var(--border);
      border-radius: 12px;
      padding: 10px 13px;
      font-size: 13px;
      box-shadow: 0 6px 14px rgba(0, 0, 0, 0.25);
    }
    .act-meta { display: flex; justify-content: space-between; font-size: 11px; color: var(--muted); margin-bottom: 3px; }

    /* Tactile 3D Buttons */
    .btn {
      background: linear-gradient(180deg, #4f8cff 0%, #2563eb 100%);
      color: #fff;
      border: 1px solid rgba(147, 197, 253, 0.35);
      border-radius: 10px;
      padding: 8px 14px;
      font-size: 12px;
      font-weight: 700;
      cursor: pointer;
      box-shadow: 0 4px 0 #1d4ed8, 0 8px 16px rgba(37, 99, 235, 0.35);
      transition: transform 0.1s ease, box-shadow 0.1s ease, filter 0.15s ease;
    }
    .btn:hover { filter: brightness(1.08); }
    .btn:active { transform: translateY(2px); box-shadow: 0 2px 0 #1d4ed8, 0 4px 8px rgba(37, 99, 235, 0.25); }
    .btn-sec {
      background: linear-gradient(180deg, #24324d 0%, #172136 100%);
      border-color: var(--border);
      color: var(--text);
      box-shadow: 0 4px 0 #0c1322, 0 6px 14px rgba(0, 0, 0, 0.35);
    }
    .btn-sec:active { box-shadow: 0 2px 0 #0c1322; }
    .btn-green {
      background: linear-gradient(180deg, #22c55e 0%, #16a34a 100%);
      border-color: rgba(134, 239, 172, 0.35);
      box-shadow: 0 4px 0 #15803d, 0 8px 16px rgba(22, 163, 74, 0.35);
    }
    .btn-red {
      background: linear-gradient(180deg, #ef4444 0%, #dc2626 100%);
      border-color: rgba(252, 165, 165, 0.35);
      box-shadow: 0 4px 0 #991b1b, 0 8px 16px rgba(220, 38, 38, 0.35);
    }
    .btn:disabled { opacity: 0.45; cursor: not-allowed; transform: none; }

    .form-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; }
    @media (max-width: 760px) { .form-grid { grid-template-columns: 1fr; } }
    label { display: block; font-size: 12px; color: var(--muted); margin-bottom: 5px; font-weight: 600; }
    input[type="text"], input[type="number"], textarea, select {
      background: rgba(8, 13, 28, 0.72);
      color: var(--text);
      border: 1px solid var(--border);
      border-radius: 10px;
      padding: 9px 11px;
      font-size: 13px;
      outline: none;
      transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }
    input[type="text"]:focus, input[type="number"]:focus, select:focus {
      border-color: rgba(96, 165, 250, 0.7);
      box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.18);
    }
    input[type="text"], input[type="number"], textarea { width: 100%; }
    .hidden { display: none; }
    .thumbs { display: flex; gap: 14px; flex-wrap: wrap; align-items: flex-start; margin-top: 8px; }
    .thumb-card {
      display: flex; flex-direction: column; gap: 6px;
      background: rgba(15, 23, 42, 0.72); border: 1px solid var(--border);
      border-radius: 12px; padding: 8px; box-shadow: 0 10px 22px rgba(0, 0, 0, 0.45);
    }
    .thumbs img, .thumb-card img {
      display: block; width: auto; height: auto;
      max-width: 280px; max-height: 280px;
      object-fit: contain; border-radius: 8px; background: #000;
      border: 1px solid var(--border);
    }
    .thumb-meta {
      display: flex; justify-content: space-between; align-items: center; gap: 10px;
      font-size: 11px; color: var(--muted);
    }
    .mono { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 12px; }
    .toast {
      position: fixed; bottom: 22px; right: 22px;
      background: rgba(15, 23, 42, 0.94);
      backdrop-filter: blur(14px);
      border: 1px solid var(--accent);
      color: var(--text);
      padding: 11px 18px;
      border-radius: 12px;
      font-size: 13px;
      z-index: 50;
      display: none;
      box-shadow: 0 14px 30px rgba(0, 0, 0, 0.55);
    }
    .upload-box {
      display: flex; flex-wrap: wrap; gap: 12px; align-items: center;
      padding: 16px; border: 1.5px dashed rgba(96, 165, 250, 0.35); border-radius: 14px;
      background: rgba(8, 13, 28, 0.52);
      transition: border-color 0.2s, box-shadow 0.2s;
    }
    .upload-box.dragover {
      border-color: var(--cyan);
      box-shadow: 0 0 24px rgba(6, 182, 212, 0.22);
    }
    .progress-wrap { width: 100%; height: 7px; background: rgba(15,23,42,0.9); border-radius: 999px; overflow: hidden; display: none; }
    .progress-bar { height: 100%; width: 0%; background: linear-gradient(90deg, #3b82f6, #06b6d4, #a855f7); transition: width 0.15s; }
    .analytics-grid { display: grid; grid-template-columns: 1.25fr 1fr; gap: 18px; margin-bottom: 18px; }
    @media (max-width: 960px) { .analytics-grid { grid-template-columns: 1fr; } }
    .wave-bar { transition: height 0.25s ease, y 0.25s ease; }
    .source-pill {
      display: inline-flex; align-items: center; gap: 7px;
      padding: 6px 11px; border-radius: 10px; font-size: 12px; font-weight: 600;
      background: rgba(8, 13, 28, 0.72); border: 1px solid var(--border);
    }

    /* ---------- Theme toggle ---------- */
    .theme-toggle { display: inline-flex; align-items: center; gap: 6px; white-space: nowrap; }
    .theme-toggle .ico-moon { display: none; }
    html[data-theme="light"] .theme-toggle .ico-moon { display: inline; }
    html[data-theme="light"] .theme-toggle .ico-sun { display: none; }

    /* ---------- Light theme ---------- */
    html[data-theme="light"] {
      color-scheme: light;
      --bg: #f4f6fb;
      --bg-2: #e9edf5;
      --panel: rgba(255, 255, 255, 0.82);
      --panel-2: rgba(241, 245, 249, 0.92);
      --border: rgba(15, 23, 42, 0.12);
      --border-glow: rgba(79, 70, 229, 0.45);
      --text: #0f172a;
      --muted: #52607a;
      --accent: #2563eb;
      --cyan: #0891b2;
      --purple: #9333ea;
      --green: #16a34a;
      --amber: #d97706;
      --red: #dc2626;
    }
    html[data-theme="dark"] { color-scheme: dark; }
    html[data-theme="light"] body {
      background: radial-gradient(circle at 15% 15%, #e0e9ff 0%, var(--bg) 55%),
                  radial-gradient(circle at 85% 80%, #efe3ff 0%, var(--bg) 50%);
    }
    html[data-theme="light"] .orb { opacity: 0.14; }
    html[data-theme="light"] .bg-3d-grid {
      background-image:
        linear-gradient(to right, rgba(37, 99, 235, 0.08) 1px, transparent 1px),
        linear-gradient(to bottom, rgba(37, 99, 235, 0.08) 1px, transparent 1px);
    }
    html[data-theme="light"] header {
      background: rgba(255, 255, 255, 0.85);
      box-shadow: 0 6px 20px rgba(15, 23, 42, 0.08);
    }
    html[data-theme="light"] .brand-title {
      background: linear-gradient(135deg, #1e3a8a 0%, #2563eb 55%, #9333ea 100%);
      -webkit-background-clip: text;
    }
    html[data-theme="light"] .tab-btn { background: rgba(255, 255, 255, 0.7); }
    html[data-theme="light"] .tab-btn.active {
      background: linear-gradient(135deg, rgba(59, 130, 246, 0.16), rgba(168, 85, 247, 0.14));
      color: #1e3a8a;
      border-color: rgba(37, 99, 235, 0.45);
      box-shadow: 0 4px 14px rgba(59, 130, 246, 0.18);
    }
    html[data-theme="light"] .hero-3d {
      background: linear-gradient(135deg, rgba(255, 255, 255, 0.92), rgba(238, 242, 255, 0.88));
      border-color: rgba(15, 23, 42, 0.1);
      box-shadow: 0 14px 34px rgba(15, 23, 42, 0.1), inset 0 1px 0 rgba(255, 255, 255, 0.9);
    }
    html[data-theme="light"] .flow-node { background: #ffffff; box-shadow: 0 2px 6px rgba(15, 23, 42, 0.08); }
    html[data-theme="light"] .flow-node.active {
      color: #0c4a6e;
      background: linear-gradient(135deg, rgba(59, 130, 246, 0.18), rgba(6, 182, 212, 0.16));
      border-color: rgba(8, 145, 178, 0.6);
    }
    html[data-theme="light"] .flow-arrow { color: rgba(71, 85, 105, 0.55); }
    html[data-theme="light"] .donut-wrap,
    html[data-theme="light"] .upload-box,
    html[data-theme="light"] .source-pill { background: rgba(255, 255, 255, 0.75); }
    html[data-theme="light"] .kpi {
      background: linear-gradient(160deg, #ffffff, #f1f5fb);
      box-shadow: 0 10px 22px rgba(15, 23, 42, 0.08), inset 0 1px 0 rgba(255, 255, 255, 0.9);
    }
    html[data-theme="light"] .kpi:hover { box-shadow: 0 16px 30px rgba(15, 23, 42, 0.14), 0 0 20px rgba(59, 130, 246, 0.15); }
    html[data-theme="light"] .kpi-val {
      background: linear-gradient(180deg, #0f172a 0%, #334155 100%);
      -webkit-background-clip: text;
    }
    html[data-theme="light"] .card,
    html[data-theme="light"] .act-item { box-shadow: 0 10px 26px rgba(15, 23, 42, 0.08), inset 0 1px 0 rgba(255, 255, 255, 0.8); }
    html[data-theme="light"] .card-head { background: rgba(15, 23, 42, 0.025); }
    html[data-theme="light"] th, html[data-theme="light"] td { border-bottom-color: rgba(15, 23, 42, 0.08); }
    html[data-theme="light"] .b-rendering { color: #1d4ed8; }
    html[data-theme="light"] .b-ready_for_review { color: #7e22ce; }
    html[data-theme="light"] .b-paused { color: #0e7490; }
    html[data-theme="light"] .b-cancelled { color: #475569; }
    html[data-theme="light"] .b-pending_approval { color: #b45309; }
    html[data-theme="light"] .b-approved, html[data-theme="light"] .b-published { color: #15803d; }
    html[data-theme="light"] .b-rejected, html[data-theme="light"] .b-failed { color: #b91c1c; }
    html[data-theme="light"] .btn-sec {
      background: linear-gradient(180deg, #ffffff 0%, #e8edf5 100%);
      box-shadow: 0 4px 0 #cbd5e1, 0 6px 14px rgba(15, 23, 42, 0.1);
    }
    html[data-theme="light"] .btn-sec:active { box-shadow: 0 2px 0 #cbd5e1; }
    html[data-theme="light"] input[type="text"],
    html[data-theme="light"] input[type="number"],
    html[data-theme="light"] textarea,
    html[data-theme="light"] select { background: #ffffff; }
    html[data-theme="light"] .toast { background: rgba(255, 255, 255, 0.96); box-shadow: 0 14px 30px rgba(15, 23, 42, 0.18); }
    html[data-theme="light"] .thumbs img { box-shadow: 0 8px 18px rgba(15, 23, 42, 0.15); }
    html[data-theme="light"] .progress-wrap { background: rgba(15, 23, 42, 0.1); }
    /* Inline-styled dark panels in markup and JS-rendered HTML */
    html[data-theme="light"] [style*="background:rgba(15,23,42"],
    html[data-theme="light"] [style*="background:rgba(8,13,28"] { background: rgba(241, 245, 249, 0.92) !important; }
    html[data-theme="light"] #hw-pill { color: #1d4ed8 !important; }
    html[data-theme="light"] [style*="color:#60a5fa"] { color: #2563eb !important; }
    html[data-theme="light"] [style*="color:#93c5fd"] { color: #1d4ed8 !important; }
    html[data-theme="light"] [style*="color:#22d3ee"] { color: #0e7490 !important; }
    html[data-theme="light"] [style*="color:#f87171"] { color: #dc2626 !important; }
    html[data-theme="light"] svg text[fill="#f8fafc"] { fill: #0f172a; }
    html[data-theme="light"] svg text[fill="#94a3b8"] { fill: #52607a; }
    html[data-theme="light"] svg circle[stroke^="rgba(148,163,184"] { stroke: rgba(15, 23, 42, 0.1); }
    html[data-theme="light"] svg rect[fill="rgba(148,163,184,0.06)"] { fill: rgba(15, 23, 42, 0.05); }
  </style>
  <script>
    (function () {
      var t = null;
      try { t = localStorage.getItem("dashboard-theme"); } catch (e) {}
      if (t !== "light" && t !== "dark") {
        t = (window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches) ? "light" : "dark";
      }
      document.documentElement.setAttribute("data-theme", t);
    })();
  </script>
</head>
<body>
  <div class="bg-3d-grid"></div>
  <div class="orb orb-1"></div>
  <div class="orb orb-2"></div>
  <div class="orb orb-3"></div>

  <header>
    <div class="brand">
      <!-- 3D Isometric Studio Cube SVG Icon -->
      <svg class="cube-logo" width="32" height="32" viewBox="0 0 36 36" fill="none" aria-hidden="true">
        <defs>
          <linearGradient id="cubeTop" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="#60a5fa" />
            <stop offset="100%" stop-color="#a855f7" />
          </linearGradient>
          <linearGradient id="cubeLeft" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#2563eb" />
            <stop offset="100%" stop-color="#1e1b4b" />
          </linearGradient>
          <linearGradient id="cubeRight" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stop-color="#06b6d4" />
            <stop offset="100%" stop-color="#0f172a" />
          </linearGradient>
        </defs>
        <polygon points="18,3 32,10.5 18,18 4,10.5" fill="url(#cubeTop)" />
        <polygon points="4,10.5 18,18 18,33 4,25.5" fill="url(#cubeLeft)" />
        <polygon points="32,10.5 18,18 18,33 32,25.5" fill="url(#cubeRight)" />
        <polygon points="15,13 23,17.5 15,22" fill="#ffffff" opacity="0.92" />
      </svg>
      <span class="brand-title">Video Automation MCP</span>
      <span class="live-pill"><span class="dot"></span><span id="conn-label">LIVE</span></span>
      <span class="mono" id="hw-pill" style="padding:3px 10px;border-radius:999px;font-size:11px;background:rgba(59,130,246,0.14);border:1px solid rgba(96,165,250,0.35);color:#93c5fd;">CPU · omnivoice</span>
    </div>
    <nav id="main-nav">
      <button class="tab-btn active" onclick="switchTab('overview', this)">Overview</button>
      <button class="tab-btn" onclick="switchTab('ingest', this)">Ingest</button>
      <button class="tab-btn" id="nav-tab-studio" onclick="switchTab('studio', this)">Edit Studio</button>
      <button class="tab-btn" onclick="switchTab('dialogue', this)">Viral Game Clipper</button>
      <button class="tab-btn" onclick="switchTab('jobs', this)">Jobs &amp; Activity</button>
      <button class="tab-btn" onclick="switchTab('config', this)">Configuration</button>
      <button class="tab-btn" onclick="refreshAll()">Refresh</button>
      <button class="tab-btn theme-toggle" id="theme-toggle" onclick="toggleTheme()" title="Switch between dark and light theme" aria-label="Toggle dark/light theme">
        <span class="ico-moon">&#9790; Dark</span><span class="ico-sun">&#9728; Light</span>
      </button>
    </nav>
  </header>

  <main>
    <section id="tab-overview">
      <!-- 3D Studio Hero & Live Graphics -->
      <div class="hero-3d">
        <div>
          <h1 class="hero-title">3D AI Video Pipeline Studio</h1>
          <p class="hero-sub">Mixed-source ingest, Whisper transcription, OmniVoice AI dubbing, dual 16:9 + 9:16 rendering, and SHA-256 approval gating.</p>
          <div class="pipeline-flow" id="pipeline-flow">
            <span class="flow-node" data-stage="ingest">1. Ingest</span>
            <span class="flow-arrow">→</span>
            <span class="flow-node" data-stage="transcribe">2. Transcribe</span>
            <span class="flow-arrow">→</span>
            <span class="flow-node" data-stage="voice">3. AI Voice</span>
            <span class="flow-arrow">→</span>
            <span class="flow-node" data-stage="render">4. 16:9 + 9:16</span>
            <span class="flow-arrow">→</span>
            <span class="flow-node" data-stage="approve">5. Approve &amp; Publish</span>
          </div>
        </div>
        <div class="hero-graphics">
          <!-- Animated AI Audio Waveform -->
          <div style="display:flex;flex-direction:column;align-items:center;gap:4px;padding:8px 12px;border-radius:14px;background:rgba(8,13,28,0.65);border:1px solid var(--border);">
            <svg width="112" height="44" viewBox="0 0 112 44" id="ai-waveform" aria-hidden="true"></svg>
            <span class="mono" style="font-size:10px;color:var(--cyan);" id="wave-label">AI AUDIO READY</span>
          </div>
          <!-- Isometric Dual-Format Graphic -->
          <svg width="110" height="84" viewBox="0 0 110 84" fill="none" aria-hidden="true">
            <defs>
              <linearGradient id="scr16" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stop-color="#3b82f6" stop-opacity="0.85" />
                <stop offset="100%" stop-color="#1e293b" stop-opacity="0.95" />
              </linearGradient>
              <linearGradient id="scr9" x1="0" y1="0" x2="1" y2="1">
                <stop offset="0%" stop-color="#a855f7" stop-opacity="0.9" />
                <stop offset="100%" stop-color="#06b6d4" stop-opacity="0.85" />
              </linearGradient>
            </defs>
            <rect x="6" y="14" width="66" height="42" rx="6" fill="url(#scr16)" stroke="#60a5fa" stroke-width="1.5" />
            <polygon points="34,27 46,35 34,43" fill="#fff" opacity="0.9" />
            <text x="12" y="50" fill="#93c5fd" font-size="8" font-family="monospace">16:9</text>
            <rect x="64" y="6" width="36" height="64" rx="7" fill="url(#scr9)" stroke="#e879f9" stroke-width="1.5" />
            <polygon points="78,31 89,38 78,45" fill="#fff" opacity="0.95" />
            <text x="71" y="62" fill="#f5d0fe" font-size="8" font-family="monospace">9:16</text>
          </svg>
          <!-- Live Status Donut Chart -->
          <div class="donut-wrap">
            <svg width="74" height="74" viewBox="0 0 74 74" id="status-donut">
              <circle cx="37" cy="37" r="28" stroke="rgba(148,163,184,0.16)" stroke-width="8" fill="none" />
              <g id="donut-segments" transform="rotate(-90 37 37)"></g>
              <text x="37" y="41" text-anchor="middle" fill="#f8fafc" font-size="14" font-weight="800" id="donut-total">0</text>
            </svg>
            <div class="donut-legend">
              <div class="leg-row"><span class="leg-dot" style="background:var(--green)"></span><span>Done / Pub</span></div>
              <div class="leg-row"><span class="leg-dot" style="background:var(--accent)"></span><span>Rendering</span></div>
              <div class="leg-row"><span class="leg-dot" style="background:var(--amber)"></span><span>Review</span></div>
              <div class="leg-row"><span class="leg-dot" style="background:var(--red)"></span><span>Failed</span></div>
            </div>
          </div>
        </div>
      </div>

      <div class="kpis" id="kpis"></div>

      <!-- Visual Analytics & Graphics Row -->
      <div class="analytics-grid">
        <div class="card">
          <div class="card-head">
            <span>Output Renditions &amp; AI Artifacts</span>
            <span class="mono" id="art-total-label">0 artifacts</span>
          </div>
          <div class="card-body">
            <svg width="100%" height="135" viewBox="0 0 460 135" id="artifact-bar-chart" aria-label="Artifact breakdown chart"></svg>
          </div>
        </div>
        <div class="card">
          <div class="card-head">
            <span>Source Mix &amp; Render Health</span>
            <span class="mono" id="health-label">100%</span>
          </div>
          <div class="card-body" style="display:flex;align-items:center;justify-content:space-between;gap:14px;flex-wrap:wrap;">
            <svg width="112" height="112" viewBox="0 0 112 112" id="health-gauge">
              <defs>
                <linearGradient id="gaugeGrad" x1="0" y1="0" x2="1" y2="1">
                  <stop offset="0%" stop-color="#06b6d4" />
                  <stop offset="100%" stop-color="#22c55e" />
                </linearGradient>
              </defs>
              <circle cx="56" cy="56" r="44" stroke="rgba(148,163,184,0.14)" stroke-width="10" fill="none" />
              <circle id="health-arc" cx="56" cy="56" r="44" stroke="url(#gaugeGrad)" stroke-width="10" fill="none" stroke-linecap="round" transform="rotate(-90 56 56)" stroke-dasharray="0 276.46" />
              <text x="56" y="54" text-anchor="middle" fill="#f8fafc" font-size="18" font-weight="800" id="health-pct">100%</text>
              <text x="56" y="70" text-anchor="middle" fill="#94a3b8" font-size="9" font-weight="700">SUCCESS</text>
            </svg>
            <div style="display:flex;flex-direction:column;gap:8px;flex:1;min-width:170px;" id="source-mix-pills"></div>
          </div>
        </div>
      </div>
    </section>

    <section id="tab-ingest" class="hidden">
      <div class="card" style="margin-bottom: 18px;">
        <div class="card-head">
          <span>Ingest Video (Device Upload or YouTube / URL)</span>
          <span class="mono" id="upload-status">Ready</span>
        </div>
        <div class="card-body">
          <div class="upload-box" id="drop-zone">
            <input type="file" id="video-file" accept="video/*,audio/*,image/*,.mp4,.mov,.mkv,.webm,.mp3,.wav,.m4a,.png,.jpg,.jpeg,.webp" />
            <input type="text" id="upload-title" placeholder="Job title (optional)" style="max-width: 200px;" />
            <select id="upload-profile">
              <option value="both">Both (16:9 + 9:16 + metadata)</option>
              <option value="landscape_16x9">Landscape 16:9</option>
              <option value="vertical_9x16">Vertical 9:16</option>
            </select>
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;">
              <input type="checkbox" id="upload-autorender" checked />
              <span>Auto-render</span>
            </label>
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;">
              <input type="checkbox" id="upload-autocaption" />
              <span>Auto-caption (Whisper)</span>
            </label>
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;">
              <input type="checkbox" id="upload-voiceclone" />
              <span>AI Voice Clone</span>
            </label>
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;">
              <input type="checkbox" id="upload-norm" checked />
              <span>Audio Normalize (-14 LUFS)</span>
            </label>
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;">
              <input type="checkbox" id="upload-nosilence" />
              <span>Remove Silences</span>
            </label>
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;">
              <input type="checkbox" id="upload-facecrop" checked />
              <span>Smart Face-Track 9:16</span>
            </label>
            <button class="btn" id="upload-btn" onclick="uploadSelectedVideo()">Upload File</button>
            <div style="width:100%;display:flex;gap:10px;align-items:center;margin-top:4px;">
              <input type="text" id="ingest-url" placeholder="Paste YouTube URL (youtube.com / youtu.be / shorts) or HTTP/S3 URL..." style="flex:1;" />
              <button class="btn btn-sec" id="ingest-url-btn" onclick="ingestUrl()">Ingest YouTube / URL</button>
            </div>
            <div style="width:100%;display:flex;gap:10px;align-items:center;flex-wrap:wrap;">
              <input type="text" id="upload-hook" placeholder="Hook Text Overlay (optional)" style="flex:1;min-width:220px;" />
              <select id="upload-hook-pos">
                <option value="top">Top</option>
                <option value="center">Center</option>
                <option value="bottom" selected>Bottom</option>
              </select>
              <select id="upload-dub-lang" title="Target AI Dub Language">
                <option value="">Dub Language: Original</option>
                <option value="en">Dub: English (en)</option>
                <option value="hi">Dub: Hindi (hi)</option>
                <option value="es">Dub: Spanish (es)</option>
                <option value="fr">Dub: French (fr)</option>
                <option value="de">Dub: German (de)</option>
                <option value="ja">Dub: Japanese (ja)</option>
              </select>
              <select id="upload-color" title="Color Look Preset">
                <option value="original">Color: Original</option>
                <option value="cinematic">Color: Cinematic</option>
                <option value="vivid">Color: Vivid Pop</option>
                <option value="warm">Color: Warm</option>
                <option value="bw">Color: B&amp;W</option>
              </select>
            </div>
            <div style="width:100%;display:flex;gap:10px;align-items:center;">
              <input type="text" id="voice-script-input" placeholder="Optional AI Voice Script (leave blank to auto-transcribe &amp; re-voice spoken audio)" style="flex:1;" />
            </div>
            <div class="progress-wrap" id="upload-progress-wrap">
              <div class="progress-bar" id="upload-progress-bar"></div>
            </div>
          </div>
        </div>
      </div>
    </section>

    <section id="tab-dialogue" class="hidden">
      <div class="card" style="margin-bottom: 18px;">
        <div class="card-head">
          <span>Viral Game Clipper (YouTube Comments, Likes, Heatmap, Catchy Dialogue &amp; Action Scenes)</span>
          <span class="mono" id="dialogue-status">Select a source</span>
        </div>
        <div class="card-body">
          <div style="background:rgba(15,23,42,0.5);border:1px solid var(--border);border-radius:10px;padding:10px 12px;margin-bottom:12px;">
            <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:8px;">
              <input type="text" id="viral-url" placeholder="Paste GTA VI / GTA V / gaming YouTube URL (youtube.com / youtu.be / shorts) or media URL..." style="flex:1;min-width:240px;" />
              <button type="button" class="btn" id="viral-ingest-url-btn" onclick="viralIngestUrlAndAnalyze()">Load URL &amp; Analyze</button>
            </div>
            <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;">
              <input type="file" id="viral-file" accept="video/*,.mp4,.mov,.mkv,.webm" style="flex:1;min-width:220px;" />
              <button type="button" class="btn btn-sec" id="viral-upload-btn" onclick="viralUploadAndAnalyze()">Upload &amp; Analyze</button>
            </div>
            <div class="progress-wrap" id="viral-upload-progress-wrap">
              <div class="progress-bar" id="viral-upload-progress-bar"></div>
            </div>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:10px;">
            <select id="dialogue-source" style="min-width:220px;max-width:300px;"></select>
            <input type="text" id="dialogue-query" placeholder="Optional game/topic focus (e.g. GTA VI, Lucia, heist, explosion) or leave blank for auto-viral" style="flex:1;min-width:240px;" />
            <label style="display:inline-flex;align-items:center;gap:5px;margin:0;font-size:12px;">Min(s): <input type="number" id="viral-min-sec" value="6" min="2" max="60" step="1" style="width:65px;" /></label>
            <label style="display:inline-flex;align-items:center;gap:5px;margin:0;font-size:12px;">Max(s): <input type="number" id="viral-max-sec" value="25" min="5" max="90" step="1" style="width:65px;" /></label>
            <label style="display:inline-flex;align-items:center;gap:5px;margin:0;font-size:12px;">Top N: <input type="number" id="viral-top-n" value="3" min="1" max="10" step="1" style="width:60px;" /></label>
            <select id="viral-profile" title="Output format">
              <option value="vertical_9x16" selected>Shorts / Reels 9:16</option>
              <option value="both">Both (16:9 + 9:16)</option>
              <option value="landscape_16x9">Landscape 16:9</option>
            </select>
            <select id="viral-layout" title="9:16 Vertical Layout">
              <option value="crop">9:16: Face-Track Crop</option>
              <option value="blur_bg">9:16: Blurred BG (Full Gameplay)</option>
              <option value="split_screen">9:16: Split-Screen</option>
            </select>
            <input type="number" id="dialogue-padding" value="2" min="0" max="15" step="0.5" style="width:72px;" title="Dialogue search buffer seconds" />
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:12px;align-items:center;margin-bottom:12px;">
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;font-size:12px;"><input type="checkbox" id="viral-refresh-comments" /><span>Refresh YT Comments/Likes</span></label>
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;font-size:12px;"><input type="checkbox" id="viral-scene-detect" checked /><span>Detect Action Scenes</span></label>
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;font-size:12px;"><input type="checkbox" id="viral-hook" checked /><span>Burn Hook Overlay</span></label>
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;font-size:12px;"><input type="checkbox" id="viral-caption" checked /><span>Auto-Caption</span></label>
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;font-size:12px;"><input type="checkbox" id="viral-karaoke" checked /><span>Word Highlight (Karaoke)</span></label>
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;font-size:12px;"><input type="checkbox" id="viral-facecrop" checked /><span>Smart 9:16 Face-Track</span></label>
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;font-size:12px;"><input type="checkbox" id="viral-norm" checked /><span>Audio Normalize</span></label>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;">
            <button class="btn" id="viral-analyze-btn" onclick="analyzeViralClips()">Analyze Viral Clips</button>
            <button class="btn btn-green" id="viral-extract-btn" onclick="autoExtractViralClips()">Auto-Extract Top Clips</button>
            <button class="btn btn-sec" id="dialogue-search-btn" onclick="findDialogueMoments()">Dialogue Search Only</button>
          </div>
          <div id="viral-progress-box" style="display:none;margin-top:12px;padding:12px;border-radius:10px;background:rgba(15,23,42,0.75);border:1px solid var(--border-glow);">
            <div style="display:flex;justify-content:space-between;align-items:center;font-size:12px;margin-bottom:6px;">
              <span id="viral-progress-stage" style="font-weight:600;color:var(--cyan);">Preparing...</span>
              <span class="mono" id="viral-progress-pct">0%</span>
            </div>
            <div style="height:8px;background:rgba(15,23,42,0.95);border-radius:999px;overflow:hidden;">
              <div id="viral-progress-bar" class="shimmer-bar" style="height:100%;width:0%;transition:width 0.35s ease;"></div>
            </div>
            <div id="viral-progress-jobs" style="margin-top:10px;display:flex;flex-direction:column;gap:8px;"></div>
          </div>
          <div id="viral-engagement-bar" style="display:none;margin-top:14px;padding:12px;border-radius:10px;background:rgba(15,23,42,0.65);border:1px solid var(--border);"></div>
          <div id="viral-top-comments" style="display:none;margin-top:10px;"></div>
          <div id="dialogue-results" style="margin-top:14px;"></div>
        </div>
      </div>
    </section>

    <section id="tab-studio" class="hidden">

      <div class="card" style="margin-bottom: 18px;">
        <div class="card-head">
          <span>Visual Edit Builder (Custom Trim, Speed, Silence Removal, Face-Track &amp; Dubbing)</span>
          <span class="mono">No MCP client needed</span>
        </div>
        <div class="card-body">
          <div id="builder-preview-wrap" style="position:relative;margin-bottom:12px;border-radius:10px;overflow:hidden;background:#050814;border:1px solid var(--border);display:none;">
            <div style="position:relative;width:100%;display:flex;justify-content:center;background:#000;overflow:hidden;">
              <video id="builder-preview-video" controls preload="metadata" style="width:100%;max-height:320px;display:block;background:#000;transition:filter 0.2s;"></video>
              <div id="builder-916-guide" style="display:none;position:absolute;top:0;bottom:0;left:50%;transform:translateX(-50%);aspect-ratio:9/16;height:100%;border:2px dashed rgba(56,189,248,0.95);box-shadow:0 0 0 9999px rgba(2,6,23,0.55);pointer-events:none;">
                <span style="position:absolute;top:6px;left:6px;font-size:10px;padding:2px 6px;border-radius:4px;background:rgba(14,165,233,0.85);color:#fff;font-weight:700;">9:16 Safe Zone</span>
              </div>
              <div id="builder-hook-preview" style="display:none;position:absolute;left:50%;transform:translateX(-50%);padding:6px 14px;border-radius:8px;background:rgba(0,0,0,0.68);color:#fff;font-weight:700;font-size:15px;pointer-events:none;text-align:center;max-width:88%;text-shadow:0 1px 4px #000;"></div>
              <div id="builder-caption-preview" style="display:none;position:absolute;left:50%;transform:translateX(-50%);padding:4px 12px;border-radius:6px;background:rgba(0,0,0,0.72);color:#fff;font-weight:700;font-size:16px;pointer-events:none;text-align:center;max-width:86%;text-shadow:0 1px 3px #000;">Sample AI Caption Preview</div>
            </div>
            <div style="display:flex;flex-wrap:wrap;gap:8px;align-items:center;justify-content:space-between;padding:8px 12px;background:rgba(15,23,42,0.85);border-top:1px solid var(--border);">
              <span class="mono" id="builder-time-readout" style="font-size:12px;">0.0s / 0.0s</span>
              <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
                <label style="display:inline-flex;align-items:center;gap:5px;margin:0;cursor:pointer;font-size:12px;"><input type="checkbox" id="builder-guide-916" onchange="updateBuilderOverlays()" /><span>9:16 Guide</span></label>
                <button type="button" class="btn btn-sec" style="padding:4px 10px;font-size:12px;" onclick="setBuilderTime('start')">Set Start = Current</button>
                <button type="button" class="btn btn-sec" style="padding:4px 10px;font-size:12px;" onclick="setBuilderTime('end')">Set End = Current</button>
                <button type="button" class="btn btn-sec" style="padding:4px 10px;font-size:12px;" onclick="previewBuilderTrim()">Play Trim</button>
                <button type="button" class="btn btn-sec" id="builder-load-transcript-btn" style="padding:4px 10px;font-size:12px;" onclick="loadBuilderTranscript()">Load Clickable Transcript</button>
              </div>
            </div>
            <div id="builder-transcript-wrap" style="display:none;max-height:190px;overflow-y:auto;padding:10px 12px;background:rgba(8,13,28,0.92);border-top:1px solid var(--border);font-size:12px;line-height:1.7;">
              <div id="builder-transcript-list"></div>
            </div>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:10px;">
            <select id="builder-source" style="min-width:220px;max-width:280px;" onchange="updateBuilderPreview()"></select>
            <button type="button" class="btn btn-sec" style="padding:6px 10px;font-size:12px;" onclick="addMontageClip()">+ Montage Clip</button>
            <input type="text" id="builder-title" placeholder="Edit title (optional)" style="max-width:200px;" />
            <input type="number" id="builder-start" placeholder="Start (s)" min="0" step="0.5" style="width:95px;" />
            <input type="number" id="builder-end" placeholder="End (s)" min="0.5" step="0.5" style="width:95px;" />
            <input type="number" id="builder-speed" value="1.0" min="0.25" max="4.0" step="0.25" style="width:85px;" title="Speed factor" />
            <select id="builder-profile">
              <option value="both">Both (16:9 + 9:16)</option>
              <option value="landscape_16x9">16:9 Only</option>
              <option value="vertical_9x16">9:16 Only</option>
            </select>
          </div>
          <div id="builder-montage-wrap" style="display:none;margin-bottom:10px;padding:8px 10px;border-radius:8px;background:rgba(15,23,42,0.55);border:1px solid var(--border);align-items:center;gap:8px;flex-wrap:wrap;">
            <span class="mono" style="font-size:12px;">Montage Sequence:</span>
            <div id="builder-montage-list" style="display:flex;gap:6px;flex-wrap:wrap;flex:1;"></div>
            <label style="display:inline-flex;align-items:center;gap:5px;margin:0;font-size:12px;">Crossfade (s): <input type="number" id="builder-crossfade" value="0.5" min="0" max="2.5" step="0.1" style="width:70px;" /></label>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:10px;">
            <input type="text" id="builder-hook" placeholder="Hook Text Overlay (optional)" style="flex:1;min-width:200px;" />
            <select id="builder-hook-pos">
              <option value="top">Top</option>
              <option value="center">Center</option>
              <option value="bottom" selected>Bottom</option>
            </select>
            <select id="builder-dub-lang" title="Target AI Dub Language">
              <option value="">Dub Language: Original</option>
              <option value="en">Dub: English (en)</option>
              <option value="hi">Dub: Hindi (hi)</option>
              <option value="es">Dub: Spanish (es)</option>
              <option value="fr">Dub: French (fr)</option>
              <option value="de">Dub: German (de)</option>
              <option value="ja">Dub: Japanese (ja)</option>
            </select>
            <select id="builder-color" title="Color Look Preset" onchange="updateBuilderOverlays()">
              <option value="original">Color: Original</option>
              <option value="cinematic">Color: Cinematic</option>
              <option value="vivid">Color: Vivid Pop</option>
              <option value="warm">Color: Warm</option>
              <option value="bw">Color: B&amp;W</option>
            </select>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:10px;">
            <select id="builder-bgm-source" style="min-width:190px;max-width:240px;" title="Background Music Source">
              <option value="">BGM: None</option>
            </select>
            <label style="display:inline-flex;align-items:center;gap:5px;margin:0;font-size:12px;">BGM Vol: <input type="number" id="builder-bgm-vol" value="0.22" min="0.05" max="1.0" step="0.05" style="width:70px;" /></label>
            <label style="display:inline-flex;align-items:center;gap:5px;margin:0;cursor:pointer;font-size:12px;"><input type="checkbox" id="builder-bgm-duck" checked /><span>Auto-Duck Voice</span></label>
            <select id="builder-wm-source" style="min-width:180px;max-width:230px;" title="Watermark Image Source">
              <option value="">Watermark: None</option>
            </select>
            <select id="builder-wm-pos" title="Watermark Corner">
              <option value="bottom-right" selected>WM: Bottom-Right</option>
              <option value="top-right">WM: Top-Right</option>
              <option value="bottom-left">WM: Bottom-Left</option>
              <option value="top-left">WM: Top-Left</option>
            </select>
            <label style="display:inline-flex;align-items:center;gap:5px;margin:0;font-size:12px;">Opacity: <input type="number" id="builder-wm-opacity" value="0.85" min="0.1" max="1.0" step="0.05" style="width:70px;" /></label>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:10px;">
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;"><input type="checkbox" id="builder-caption" onchange="updateBuilderOverlays()" /><span>Auto-Caption</span></label>
            <select id="builder-cap-color" onchange="updateBuilderOverlays()" title="Caption Color">
              <option value="white" selected>Caption: White</option>
              <option value="yellow">Caption: Yellow</option>
              <option value="cyan">Caption: Cyan</option>
              <option value="lime">Caption: Lime</option>
            </select>
            <select id="builder-cap-pos" onchange="updateBuilderOverlays()" title="Caption Position">
              <option value="bottom" selected>Pos: Bottom</option>
              <option value="center">Pos: Center</option>
              <option value="top">Pos: Top</option>
            </select>
            <label style="display:inline-flex;align-items:center;gap:5px;margin:0;font-size:12px;">Size: <input type="number" id="builder-cap-size" value="20" min="12" max="48" step="2" style="width:65px;" onchange="updateBuilderOverlays()" /></label>
            <label style="display:inline-flex;align-items:center;gap:5px;margin:0;cursor:pointer;font-size:12px;"><input type="checkbox" id="builder-cap-bg" checked onchange="updateBuilderOverlays()" /><span>Box BG</span></label>
            <label style="display:inline-flex;align-items:center;gap:5px;margin:0;cursor:pointer;font-size:12px;"><input type="checkbox" id="builder-cap-karaoke" checked onchange="updateBuilderOverlays()" /><span>Word Highlight</span></label>
            <select id="builder-cap-hilite" onchange="updateBuilderOverlays()" title="Active Word Highlight Color">
              <option value="yellow" selected>Pop: Yellow</option>
              <option value="lime">Pop: Lime</option>
              <option value="cyan">Pop: Cyan</option>
              <option value="gold">Pop: Gold</option>
            </select>
            <select id="builder-layout" title="9:16 Vertical Layout">
              <option value="crop">9:16: Face-Track Crop</option>
              <option value="blur_bg">9:16: Blurred BG (Full Gameplay)</option>
              <option value="split_screen">9:16: Split-Screen</option>
            </select>
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:14px;align-items:center;">
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;"><input type="checkbox" id="builder-norm" checked /><span>Audio Normalize (-14 LUFS)</span></label>
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;"><input type="checkbox" id="builder-nosilence" /><span>Remove Silences</span></label>
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;"><input type="checkbox" id="builder-facecrop" checked /><span>Smart Face-Track 9:16</span></label>
            <label style="display:inline-flex;align-items:center;gap:6px;margin:0;cursor:pointer;"><input type="checkbox" id="builder-voice" /><span>AI Voice Clone</span></label>
            <button class="btn" onclick="submitCustomEdit()">Render Custom Edit</button>
          </div>
        </div>
      </div>
    </section>

    <section id="tab-jobs" class="hidden">
      <div class="grid-2">
        <div class="card">
          <div class="card-head" style="flex-wrap:wrap;gap:8px;">
            <span>Processing Jobs</span>
            <div style="display:flex;gap:6px;flex-wrap:wrap;align-items:center;" id="job-filters">
              <button class="tab-btn active" style="padding:3px 9px;font-size:11px;" onclick="setJobFilter('all', this)">All</button>
              <button class="tab-btn" style="padding:3px 9px;font-size:11px;" onclick="setJobFilter('rendering', this)">Rendering</button>
              <button class="tab-btn" style="padding:3px 9px;font-size:11px;" onclick="setJobFilter('ready_for_review', this)">Ready</button>
              <button class="tab-btn" style="padding:3px 9px;font-size:11px;" onclick="setJobFilter('pending_approval', this)">Pending</button>
              <button class="tab-btn" style="padding:3px 9px;font-size:11px;" onclick="setJobFilter('published', this)">Published</button>
              <button class="tab-btn" style="padding:3px 9px;font-size:11px;" onclick="setJobFilter('failed', this)">Failed</button>
              <span class="mono" id="jobs-count" style="margin-left:4px;">0 jobs</span>
            </div>
          </div>
          <div class="card-body" style="padding: 0 14px 14px; overflow-x: auto;">
            <table>
              <thead>
                <tr>
                  <th>Job</th>
                  <th>Profile</th>
                  <th>Status</th>
                  <th>Ops</th>
                  <th>Updated</th>
                </tr>
              </thead>
              <tbody id="jobs-tbody"></tbody>
            </table>
          </div>
        </div>

        <div class="card">
          <div class="card-head">
            <span>Live Activity Feed</span>
            <span class="mono" id="act-count">0 events</span>
          </div>
          <div class="card-body">
            <div class="activity-list" id="activity-list"></div>
          </div>
        </div>
      </div>

      <div class="card" id="inspector-card" style="margin-top: 18px; display: none;">
        <div class="card-head">
          <span id="insp-title">Job Inspector</span>
          <button class="btn btn-sec" onclick="closeInspector()">Close</button>
        </div>
        <div class="card-body" id="insp-body"></div>
      </div>
    </section>

    <section id="tab-config" class="hidden">
      <div class="card">
        <div class="card-head">
          <span>Server &amp; Pipeline Configuration</span>
          <span class="mono" id="cfg-path"></span>
        </div>
        <div class="card-body">
          <form id="config-form" onsubmit="saveConfig(event)">
            <div class="form-grid">
              <div>
                <label>Allowed Local Roots (comma-separated)</label>
                <input type="text" id="cfg-roots" />
              </div>
              <div>
                <label>Release Directory</label>
                <input type="text" id="cfg-release" />
              </div>
              <div>
                <label>Webhook URL (optional)</label>
                <input type="text" id="cfg-webhook" placeholder="https://..." />
              </div>
              <div>
                <label>FFmpeg Timeout (seconds)</label>
                <input type="number" id="cfg-ffmpeg-timeout" min="10" />
              </div>
              <div>
                <label>Max Remote Download (MiB, 0 = unlimited)</label>
                <input type="number" id="cfg-max-dl" min="0" />
              </div>
              <div>
                <label>Download Timeout (seconds)</label>
                <input type="number" id="cfg-dl-timeout" min="5" />
              </div>
              <div>
                <label>LLM Base URL (Ollama / LM Studio / Gemini / OpenAI)</label>
                <input type="text" id="cfg-llm-url" placeholder="http://localhost:11434/v1" />
              </div>
              <div>
                <label>LLM Model</label>
                <input type="text" id="cfg-llm-model" placeholder="llama3.2" />
              </div>
              <div>
                <label>LLM API Key (optional for local Ollama)</label>
                <input type="password" id="cfg-llm-key" placeholder="Leave blank to keep existing" />
              </div>
            </div>
            <div style="margin-top: 14px; display: flex; align-items: center; gap: 8px;">
              <input type="checkbox" id="cfg-private-urls" />
              <label for="cfg-private-urls" style="margin: 0;">Allow Private/Localhost URLs (disable SSRF block for local testing)</label>
            </div>
            <div style="margin-top: 16px;">
              <button type="submit" class="btn">Save Configuration</button>
            </div>
          </form>
        </div>
      </div>
    </section>
  </main>

  <footer style="position:relative;z-index:1;max-width:1380px;margin:0 auto 28px;padding:0 26px;">
    <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;padding:14px 20px;border-radius:14px;background:var(--panel);border:1px solid var(--border);backdrop-filter:blur(14px);box-shadow:0 12px 28px rgba(0,0,0,0.35),inset 0 1px 0 rgba(255,255,255,0.08);font-size:12px;color:var(--muted);">
      <span>Designed and built by <strong style="color:var(--text);">Abhay Sriwastav</strong></span>
      <span class="mono">Video Automation MCP · <a href="https://github.com/Abhaysriwastav/MCP-Server" target="_blank" style="color:#60a5fa;text-decoration:none;">GitHub</a></span>
    </div>
  </footer>

  <div class="toast" id="toast"></div>

  <script>
    let selectedJobId = null;
    let lastInspectedSig = null;
    let hasActiveRender = false;
    let activeJobFilter = "all";
    let lastJobsCache = [];

    function setJobFilter(status, btn) {
      activeJobFilter = status;
      document.querySelectorAll("#job-filters .tab-btn").forEach(b => b.classList.remove("active"));
      if (btn) btn.classList.add("active");
      renderJobs(lastJobsCache);
    }

    function toggleTheme() {
      const root = document.documentElement;
      const next = root.getAttribute("data-theme") === "light" ? "dark" : "light";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("dashboard-theme", next); } catch (e) {}
    }

    function showToast(msg) {
      const el = document.getElementById("toast");
      el.textContent = msg;
      el.style.display = "block";
      setTimeout(() => { el.style.display = "none"; }, 3200);
    }

    function switchTab(name, btn) {
      const tabs = ["overview", "ingest", "studio", "dialogue", "jobs", "config"];
      for (const t of tabs) {
        const el = document.getElementById(`tab-${t}`);
        if (el) el.classList.toggle("hidden", t !== name);
      }
      document.querySelectorAll("#main-nav .tab-btn").forEach(b => b.classList.remove("active"));
      if (btn) btn.classList.add("active");
      if (name === "config") loadConfig();
    }

    function fmtTime(iso) {
      if (!iso) return "";
      return new Date(iso).toLocaleTimeString();
    }

    async function refreshAll() {
      const res = await fetch("/api/overview");
      const data = await res.json();
      renderKPIs(data.summary);
      renderStatusDonut(data.summary);
      renderAnalyticsGraphics(data.jobs, data.sources || [], data.summary);
      lastJobsCache = data.jobs || [];
      renderJobs(lastJobsCache);
      renderPipelineFlow(lastJobsCache);
      if (typeof renderViralProgressJobs === "function") renderViralProgressJobs(lastJobsCache);
      if (data.system) {
        const enc = data.system.nvenc ? "NVENC" : "libx264";
        document.getElementById("hw-pill").textContent = `${data.system.compute} · ${enc} · ${data.system.voice_provider}`;
      }
      renderActivity(data.activity);
      renderSourceSelect(data.sources || []);
      if (selectedJobId) {
        const job = data.jobs.find(j => j.job_id === selectedJobId);
        if (job) renderInspector(job);
      }
    }

    function renderAnalyticsGraphics(jobs, sources, summary) {
      // 1. Artifact 3D Bar Chart
      const counts = { "16:9": 0, "9:16": 0, "AI Voice": 0, "Captions": 0, "Thumbs": 0 };
      let totalArtifacts = 0;
      jobs.forEach(j => {
        (j.artifacts || []).forEach(a => {
          totalArtifacts++;
          if (a.kind === "video_16x9") counts["16:9"]++;
          else if (a.kind === "video_9x16") counts["9:16"]++;
          else if (a.kind === "voice_dub") counts["AI Voice"]++;
          else if (a.kind === "subtitles_srt") counts["Captions"]++;
          else if (a.kind === "thumbnail") counts["Thumbs"]++;
        });
      });
      document.getElementById("art-total-label").textContent = `${totalArtifacts} artifacts`;
      const labels = Object.keys(counts);
      const maxVal = Math.max(1, ...Object.values(counts));
      const colors = ["#3b82f6", "#a855f7", "#06b6d4", "#f59e0b", "#22c55e"];
      const barSvg = document.getElementById("artifact-bar-chart");
      barSvg.innerHTML = labels.map((lbl, idx) => {
        const val = counts[lbl];
        const barH = Math.max(6, Math.round((val / maxVal) * 78));
        const x = 22 + idx * 88;
        const y = 96 - barH;
        const col = colors[idx];
        return `
          <rect x="${x}" y="18" width="46" height="78" rx="8" fill="rgba(148,163,184,0.06)" />
          <rect x="${x}" y="${y}" width="46" height="${barH}" rx="8" fill="${col}" opacity="0.88" />
          <rect x="${x + 4}" y="${y + 2}" width="38" height="4" rx="2" fill="#ffffff" opacity="0.28" />
          <text x="${x + 23}" y="${y - 5}" text-anchor="middle" fill="#f8fafc" font-size="11" font-weight="700">${val}</text>
          <text x="${x + 23}" y="116" text-anchor="middle" fill="#94a3b8" font-size="11" font-weight="600">${lbl}</text>
        `;
      }).join("");

      // 2. Render Health Radial Gauge
      const done = (summary.ready_for_review || 0) + (summary.pending_approval || 0) + (summary.approved || 0) + (summary.published || 0);
      const failed = (summary.failed || 0) + (summary.rejected || 0);
      const pct = (done + failed) > 0 ? Math.round((done / (done + failed)) * 100) : 100;
      const circ = 2 * Math.PI * 44;
      const arcLen = (pct / 100) * circ;
      document.getElementById("health-arc").setAttribute("stroke-dasharray", `${arcLen} ${circ - arcLen}`);
      document.getElementById("health-pct").textContent = `${pct}%`;
      document.getElementById("health-label").textContent = `${done} ok / ${failed} err`;

      // 3. Source Mix Pills
      const srcCounts = { local: 0, youtube: 0, http: 0, s3: 0 };
      sources.forEach(s => { srcCounts[s.kind] = (srcCounts[s.kind] || 0) + 1; });
      document.getElementById("source-mix-pills").innerHTML = `
        <div class="source-pill"><span style="color:#60a5fa">●</span><span>Local / Device</span><span class="mono" style="margin-left:auto">${srcCounts.local}</span></div>
        <div class="source-pill"><span style="color:#f87171">▶</span><span>YouTube Links</span><span class="mono" style="margin-left:auto">${srcCounts.youtube}</span></div>
        <div class="source-pill"><span style="color:#22d3ee">☁</span><span>HTTP / S3</span><span class="mono" style="margin-left:auto">${srcCounts.http + srcCounts.s3}</span></div>
      `;
    }

    // Animated AI Waveform SVG
    function tickWaveform() {
      const svg = document.getElementById("ai-waveform");
      if (!svg) return;
      const bars = 18;
      const active = hasActiveRender;
      document.getElementById("wave-label").textContent = active ? "SYNTHESIZING" : "AI AUDIO READY";
      let html = "";
      for (let i = 0; i < bars; i++) {
        const h = active ? (8 + Math.floor(Math.random() * 28)) : (6 + Math.floor(Math.sin(Date.now() / 450 + i * 0.6) * 5 + 6));
        const y = Math.round((44 - h) / 2);
        const col = i % 3 === 0 ? "#3b82f6" : (i % 3 === 1 ? "#06b6d4" : "#a855f7");
        html += `<rect class="wave-bar" x="${2 + i * 6}" y="${y}" width="3.5" height="${h}" rx="2" fill="${col}" />`;
      }
      svg.innerHTML = html;
    }
    setInterval(tickWaveform, 260);
    tickWaveform();

    function renderStatusDonut(s) {
      const total = s.total_jobs || 0;
      document.getElementById("donut-total").textContent = total;
      const group = document.getElementById("donut-segments");
      if (!total) {
        group.innerHTML = "";
        return;
      }
      const slices = [
        { val: (s.published || 0) + (s.approved || 0), color: "#22c55e" },
        { val: s.rendering || 0, color: "#3b82f6" },
        { val: (s.ready_for_review || 0) + (s.pending_approval || 0) + (s.draft || 0), color: "#f59e0b" },
        { val: (s.failed || 0) + (s.rejected || 0), color: "#ef4444" },
      ];
      const circ = 2 * Math.PI * 28;
      let offset = 0;
      group.innerHTML = slices.filter(sl => sl.val > 0).map(sl => {
        const len = (sl.val / total) * circ;
        const el = `<circle cx="37" cy="37" r="28" fill="none" stroke="${sl.color}" stroke-width="8" stroke-dasharray="${len} ${circ - len}" stroke-dashoffset="${-offset}" stroke-linecap="round" />`;
        offset += len;
        return el;
      }).join("");
    }

    function renderPipelineFlow(jobs) {
      const active = jobs.find(j => j.status === "rendering");
      const nodes = document.querySelectorAll("#pipeline-flow .flow-node");
      nodes.forEach(n => n.classList.remove("active"));
      if (!active) return;
      const st = (active.progress_stage || "").toLowerCase();
      let target = "render";
      if (st.includes("prepar")) target = "ingest";
      else if (st.includes("transcrib") || st.includes("caption")) target = "transcribe";
      else if (st.includes("voice")) target = "voice";
      else if (st.includes("export")) target = "render";
      nodes.forEach(n => { if (n.dataset.stage === target) n.classList.add("active"); });
    }

    window._sourcesMap = {};

    function renderSourceSelect(sources) {
      window._sourcesMap = {};
      for (const s of sources) window._sourcesMap[s.source_id] = s;
      for (const id of ["dialogue-source", "builder-source"]) {
        const sel = document.getElementById(id);
        if (!sel) continue;
        const prev = sel.value;
        if (!sources.length) {
          sel.innerHTML = `<option value="">No sources ingested yet</option>`;
          continue;
        }
        sel.innerHTML = sources.map(s => {
          const label = (s.probe && s.probe.youtube && s.probe.youtube.title) || s.filename;
          return `<option value="${s.source_id}">${label} (${s.source_id})</option>`;
        }).join("");
        if (prev && sources.some(s => s.source_id === prev)) sel.value = prev;
      }
      const bgmSel = document.getElementById("builder-bgm-source");
      if (bgmSel) {
        const prevBgm = bgmSel.value;
        bgmSel.innerHTML = `<option value="">BGM: None</option>` + sources.map(s => `<option value="${s.source_id}">BGM: ${s.filename} (${s.source_id})</option>`).join("");
        if (prevBgm && sources.some(s => s.source_id === prevBgm)) bgmSel.value = prevBgm;
      }
      const wmSel = document.getElementById("builder-wm-source");
      if (wmSel) {
        const prevWm = wmSel.value;
        wmSel.innerHTML = `<option value="">Watermark: None</option>` + sources.map(s => `<option value="${s.source_id}">Logo: ${s.filename} (${s.source_id})</option>`).join("");
        if (prevWm && sources.some(s => s.source_id === prevWm)) wmSel.value = prevWm;
      }
      updateBuilderPreview();
    }

    window._montageClips = [];

    function addMontageClip() {
      const sid = document.getElementById("builder-source").value;
      if (!sid) {
        showToast("Select a source clip first.");
        return;
      }
      window._montageClips.push(sid);
      renderMontageList();
    }

    function removeMontageClip(idx) {
      window._montageClips.splice(idx, 1);
      renderMontageList();
    }

    function renderMontageList() {
      const wrap = document.getElementById("builder-montage-wrap");
      const listEl = document.getElementById("builder-montage-list");
      if (!window._montageClips.length) {
        wrap.style.display = "none";
        listEl.innerHTML = "";
        return;
      }
      wrap.style.display = "flex";
      listEl.innerHTML = window._montageClips.map((sid, i) => {
        const src = window._sourcesMap[sid];
        const name = (src && src.filename) || sid;
        return `<span class="badge b-ready_for_review" style="display:inline-flex;align-items:center;gap:6px;">${i + 1}. ${name} <button type="button" onclick="removeMontageClip(${i})" style="background:none;border:none;color:inherit;cursor:pointer;font-weight:700;padding:0;">&times;</button></span>`;
      }).join("");
    }

    function updateBuilderPreview() {
      const wrap = document.getElementById("builder-preview-wrap");
      const video = document.getElementById("builder-preview-video");
      const sourceId = document.getElementById("builder-source").value;
      const src = window._sourcesMap[sourceId];
      if (!src || !src.local_path) {
        wrap.style.display = "none";
        if (video.getAttribute("src")) video.removeAttribute("src");
        return;
      }
      wrap.style.display = "block";
      const nextSrc = `/api/files?path=${encodeURIComponent(src.local_path)}`;
      if (video.dataset.loadedPath !== nextSrc) {
        video.dataset.loadedPath = nextSrc;
        video.src = nextSrc;
        video.load();
      }
      const spd = Number(document.getElementById("builder-speed").value || 1.0);
      if (spd >= 0.25 && spd <= 4.0) video.playbackRate = spd;
      updateBuilderOverlays();
    }

    function updateBuilderOverlays() {
      updateBuilderHookPreview();
      const guide = document.getElementById("builder-916-guide");
      if (guide) guide.style.display = document.getElementById("builder-guide-916").checked ? "block" : "none";

      const video = document.getElementById("builder-preview-video");
      const colorPreset = document.getElementById("builder-color").value;
      const cssFilters = {
        original: "none",
        cinematic: "contrast(1.12) saturate(0.88) brightness(0.98)",
        vivid: "contrast(1.10) saturate(1.28) brightness(1.02)",
        warm: "saturate(1.10) sepia(0.18)",
        bw: "grayscale(1) contrast(1.15)",
      };
      video.style.filter = cssFilters[colorPreset] || "none";

      const capEl = document.getElementById("builder-caption-preview");
      const capOn = document.getElementById("builder-caption").checked;
      if (!capOn) {
        capEl.style.display = "none";
      } else {
        const capColor = document.getElementById("builder-cap-color").value;
        const capPos = document.getElementById("builder-cap-pos").value;
        const capSize = Number(document.getElementById("builder-cap-size").value || 20);
        const capBg = document.getElementById("builder-cap-bg").checked;
        capEl.style.display = "block";
        capEl.style.color = capColor;
        capEl.style.fontSize = `${Math.max(12, Math.min(34, capSize * 0.85))}px`;
        capEl.style.background = capBg ? "rgba(0,0,0,0.72)" : "transparent";
        capEl.style.top = capPos === "top" ? "18px" : capPos === "center" ? "46%" : "auto";
        capEl.style.bottom = capPos === "bottom" ? "18px" : "auto";
      }
    }

    function updateBuilderHookPreview() {
      const el = document.getElementById("builder-hook-preview");
      const text = document.getElementById("builder-hook").value.trim();
      const pos = document.getElementById("builder-hook-pos").value;
      if (!text) {
        el.style.display = "none";
        return;
      }
      el.textContent = text;
      el.style.display = "block";
      el.style.top = pos === "top" ? "16px" : pos === "center" ? "44%" : "auto";
      el.style.bottom = pos === "bottom" ? "58px" : "auto";
    }

    function setBuilderTime(which) {
      const video = document.getElementById("builder-preview-video");
      const val = Number((video.currentTime || 0).toFixed(1));
      document.getElementById(which === "start" ? "builder-start" : "builder-end").value = val;
      showToast(`Set ${which} to ${val}s`);
    }

    function previewBuilderTrim() {
      const video = document.getElementById("builder-preview-video");
      const st = Number(document.getElementById("builder-start").value || 0);
      const spd = Number(document.getElementById("builder-speed").value || 1.0);
      video.currentTime = st;
      if (spd >= 0.25 && spd <= 4.0) video.playbackRate = spd;
      video.play();
    }

    function seekBuilderVideo(sec, autoPlay) {
      const video = document.getElementById("builder-preview-video");
      if (!video) return;
      video.currentTime = Math.max(0, Number(sec || 0));
      if (autoPlay) video.play();
    }

    function setBuilderBound(which, sec) {
      const val = Number(Number(sec || 0).toFixed(1));
      document.getElementById(which === "start" ? "builder-start" : "builder-end").value = val;
      showToast(`Set ${which} to ${val}s`);
    }

    async function loadBuilderTranscript() {
      const sourceId = document.getElementById("builder-source").value;
      const btn = document.getElementById("builder-load-transcript-btn");
      const wrap = document.getElementById("builder-transcript-wrap");
      const list = document.getElementById("builder-transcript-list");
      if (!sourceId) {
        showToast("Select a source video first.");
        return;
      }
      btn.disabled = true;
      btn.textContent = "Transcribing...";
      try {
        const res = await fetch(`/api/sources/${sourceId}/transcribe`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({}),
        });
        const data = await res.json();
        if (!res.ok) {
          showToast(`Transcript error: ${data.error || res.status}`);
          return;
        }
        const segs = data.segments || [];
        wrap.style.display = "block";
        if (!segs.length) {
          list.innerHTML = `<div style="color:var(--muted);">No spoken words detected in this video.</div>`;
          return;
        }
        list.innerHTML = segs.map((seg) => {
          const st = Number(seg.start || 0).toFixed(1);
          const en = Number(seg.end || 0).toFixed(1);
          const words = (seg.words && seg.words.length)
            ? seg.words.map((w) => {
                const ws = Number(w.start || seg.start || 0).toFixed(2);
                return `<span onclick="seekBuilderVideo(${ws}, true)" style="cursor:pointer;padding:1px 3px;border-radius:4px;" title="Jump to ${ws}s">${escHtml(w.word)}</span>`;
              }).join(" ")
            : `<span onclick="seekBuilderVideo(${st}, true)" style="cursor:pointer;">${escHtml(seg.text)}</span>`;
          return `<div style="display:flex;align-items:baseline;gap:8px;margin-bottom:4px;border-bottom:1px solid rgba(148,163,184,0.08);padding-bottom:3px;">
            <span class="mono" style="color:var(--cyan);min-width:86px;cursor:pointer;" onclick="seekBuilderVideo(${st}, true)">[${st}s-${en}s]</span>
            <span style="flex:1;">${words}</span>
            <button type="button" class="btn btn-sec" style="padding:1px 6px;font-size:10px;" onclick="setBuilderBound('start', ${st})">In</button>
            <button type="button" class="btn btn-sec" style="padding:1px 6px;font-size:10px;" onclick="setBuilderBound('end', ${en})">Out</button>
          </div>`;
        }).join("");
        showToast(`Loaded ${segs.length} clickable transcript segment(s)`);
      } catch (err) {
        showToast(String(err));
      } finally {
        btn.disabled = false;
        btn.textContent = "Load Clickable Transcript";
      }
    }

    (() => {
      const video = document.getElementById("builder-preview-video");
      const readout = document.getElementById("builder-time-readout");
      const updateReadout = () => {
        const cur = (video.currentTime || 0).toFixed(1);
        const dur = Number.isFinite(video.duration) ? video.duration.toFixed(1) : "0.0";
        readout.textContent = `${cur}s / ${dur}s`;
        const en = document.getElementById("builder-end").value;
        if (en !== "" && !video.paused && video.currentTime >= Number(en)) {
          video.pause();
        }
      };
      video.addEventListener("timeupdate", updateReadout);
      video.addEventListener("loadedmetadata", updateReadout);
      document.getElementById("builder-hook").addEventListener("input", updateBuilderHookPreview);
      document.getElementById("builder-hook-pos").addEventListener("change", updateBuilderHookPreview);
      document.getElementById("builder-speed").addEventListener("input", () => {
        const spd = Number(document.getElementById("builder-speed").value || 1.0);
        if (spd >= 0.25 && spd <= 4.0) video.playbackRate = spd;
      });
    })();

    async function submitCustomEdit() {
      const sourceId = document.getElementById("builder-source").value;
      const sourceIds = window._montageClips.length ? [...window._montageClips] : (sourceId ? [sourceId] : []);
      if (!sourceIds.length) {
        showToast("Please upload or ingest a video first.");
        return;
      }
      const ops = [];
      if (sourceIds.length > 1) {
        const xfade = Number(document.getElementById("builder-crossfade").value || 0.5);
        if (xfade > 0) ops.push({ op: "crossfade_merge", transition_sec: xfade });
      }
      const st = document.getElementById("builder-start").value;
      const en = document.getElementById("builder-end").value;
      if (st !== "" || en !== "") {
        const trimOp = { op: "trim", start_sec: st !== "" ? Number(st) : 0 };
        if (en !== "") trimOp.end_sec = Number(en);
        ops.push(trimOp);
      }
      const spd = Number(document.getElementById("builder-speed").value || 1.0);
      if (Math.abs(spd - 1.0) > 0.01) ops.push({ op: "speed", factor: spd });
      const colorPreset = document.getElementById("builder-color").value;
      if (colorPreset && colorPreset !== "original") ops.push({ op: "color_preset", preset: colorPreset });
      const wmSource = document.getElementById("builder-wm-source").value;
      if (wmSource) {
        ops.push({
          op: "watermark",
          image_source_id: wmSource,
          position: document.getElementById("builder-wm-pos").value,
          opacity: Number(document.getElementById("builder-wm-opacity").value || 0.85),
        });
      }
      if (document.getElementById("builder-nosilence").checked) ops.push({ op: "remove_silences" });
      if (document.getElementById("builder-norm").checked) ops.push({ op: "audio_normalize", target_i: -14.0 });
      const hookText = document.getElementById("builder-hook").value.trim();
      if (hookText) {
        ops.push({
          op: "text_overlay",
          text: hookText,
          position: document.getElementById("builder-hook-pos").value,
        });
      }
      const bLayout = document.getElementById("builder-layout").value || "crop";
      if (document.getElementById("builder-facecrop").checked || bLayout !== "crop") {
        ops.push({ op: "smart_crop", enabled: document.getElementById("builder-facecrop").checked, layout: bLayout });
      }
      const bgmSource = document.getElementById("builder-bgm-source").value;
      if (bgmSource) {
        ops.push({
          op: "background_music",
          audio_source_id: bgmSource,
          music_volume: Number(document.getElementById("builder-bgm-vol").value || 0.22),
          ducking: document.getElementById("builder-bgm-duck").checked,
        });
      }
      const dubLang = document.getElementById("builder-dub-lang").value;
      const scriptText = document.getElementById("voice-script-input").value.trim() || null;
      if (document.getElementById("builder-voice").checked || dubLang) {
        ops.push({
          op: "voice_clone",
          script_text: scriptText,
          target_language: dubLang || null,
        });
      }
      if (document.getElementById("builder-caption").checked) {
        ops.push({
          op: "auto_caption",
          font_size: Number(document.getElementById("builder-cap-size").value || 20),
          font_color: document.getElementById("builder-cap-color").value,
          position: document.getElementById("builder-cap-pos").value,
          highlight_bg: document.getElementById("builder-cap-bg").checked,
          word_highlight: document.getElementById("builder-cap-karaoke").checked,
          highlight_color: document.getElementById("builder-cap-hilite").value,
        });
      }

      const title = document.getElementById("builder-title").value.trim() || "Custom Studio Edit";
      const profile = document.getElementById("builder-profile").value;
      const res = await fetch("/api/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title,
          source_ids: sourceIds,
          output_profile: profile,
          operations: ops,
          auto_render: true,
        }),
      });
      const data = await res.json();
      if (res.ok && data.job) {
        showToast(`Started custom render ${data.job.job_id}`);
        await refreshAll();
      } else {
        showToast(`Render error: ${data.error || res.status}`);
      }
    }

    window._viralMoments = [];

    function escHtml(str) {
      return String(str || "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;");
    }

    function renderViralEngagement(eng, comments) {
      const bar = document.getElementById("viral-engagement-bar");
      const commEl = document.getElementById("viral-top-comments");
      if (!eng) {
        bar.style.display = "none";
        commEl.style.display = "none";
        return;
      }
      const views = Number(eng.view_count || 0).toLocaleString();
      const likes = Number(eng.like_count || 0).toLocaleString();
      const ratioPct = ((Number(eng.like_ratio || 0)) * 100).toFixed(2);
      bar.style.display = "block";
      bar.innerHTML = `
        <div style="display:flex;flex-wrap:wrap;gap:14px;align-items:center;justify-content:space-between;">
          <div>
            <strong>${escHtml(eng.title || "")}</strong>
            ${eng.uploader ? `<span class="mono" style="margin-left:8px;color:var(--muted)">by ${escHtml(eng.uploader)}</span>` : ""}
          </div>
          <div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;" class="mono">
            <span class="badge b-ready_for_review">Grade ${escHtml(eng.engagement_grade || "C")}</span>
            <span>Views: ${views}</span>
            <span>Likes: ${likes} (${ratioPct}%)</span>
            <span>Comments Analyzed: ${eng.comments_analyzed || 0}</span>
            <span>Heatmap Peaks: ${eng.heatmap_peaks || 0}</span>
          </div>
        </div>
      `;
      if (comments && comments.length) {
        commEl.style.display = "block";
        commEl.innerHTML = `
          <details style="padding:8px 12px;border-radius:8px;background:rgba(15,23,42,0.5);border:1px solid var(--border);">
            <summary style="cursor:pointer;font-size:12px;font-weight:600;">Top Liked Comments (${comments.length})</summary>
            <div style="margin-top:8px;display:flex;flex-direction:column;gap:6px;">
              ${comments.map(c => `<div style="font-size:12px;color:var(--muted);"><span class="badge b-pending_approval" style="margin-right:6px;">${Number(c.likes || 0).toLocaleString()} likes</span>${escHtml(c.text)}</div>`).join("")}
            </div>
          </details>
        `;
      } else {
        commEl.style.display = "none";
        commEl.innerHTML = "";
      }
    }

    async function viralIngestUrl() {
      const urlInput = document.getElementById("viral-url");
      const btn = document.getElementById("viral-ingest-url-btn");
      const statusEl = document.getElementById("dialogue-status");
      const uri = urlInput.value.trim();
      if (!uri) {
        showToast("Please paste a YouTube or video URL first.");
        return null;
      }
      btn.disabled = true;
      statusEl.textContent = "Downloading YouTube video & comments...";
      try {
        const res = await fetch("/api/ingest", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ uri }),
        });
        const data = await res.json();
        if (!res.ok) {
          statusEl.textContent = "URL ingest failed";
          showToast(`Ingest error: ${data.error || res.status}`);
          return null;
        }
        const src = data.source;
        statusEl.textContent = `Loaded ${src.filename} (${src.source_id})`;
        showToast(`Loaded ${src.filename} (${src.source_id})`);
        urlInput.value = "";
        await refreshAll();
        document.getElementById("dialogue-source").value = src.source_id;
        return src.source_id;
      } catch (err) {
        statusEl.textContent = "URL ingest error";
        showToast(String(err));
        return null;
      } finally {
        btn.disabled = false;
      }
    }

    function viralUploadFile() {
      return new Promise((resolve) => {
        const fileInput = document.getElementById("viral-file");
        const file = fileInput.files && fileInput.files[0];
        const btn = document.getElementById("viral-upload-btn");
        const statusEl = document.getElementById("dialogue-status");
        const pWrap = document.getElementById("viral-upload-progress-wrap");
        const bar = document.getElementById("viral-upload-progress-bar");
        if (!file) {
          showToast("Please choose a video file first.");
          resolve(null);
          return;
        }
        btn.disabled = true;
        pWrap.style.display = "block";
        bar.style.width = "0%";
        statusEl.textContent = `Uploading ${file.name}...`;

        const xhr = new XMLHttpRequest();
        xhr.open("POST", "/api/upload", true);
        xhr.setRequestHeader("X-Filename", encodeURIComponent(file.name));
        xhr.upload.onprogress = (e) => {
          if (e.lengthComputable) {
            const pct = Math.round((e.loaded / e.total) * 100);
            bar.style.width = pct + "%";
            statusEl.textContent = `Uploading ${file.name} (${pct}%)`;
          }
        };
        xhr.onload = async () => {
          btn.disabled = false;
          setTimeout(() => { pWrap.style.display = "none"; }, 1200);
          try {
            const data = JSON.parse(xhr.responseText || "{}");
            if (xhr.status >= 400 || !data.source) {
              statusEl.textContent = "Upload failed";
              showToast(`Upload error: ${data.error || xhr.status}`);
              resolve(null);
              return;
            }
            const src = data.source;
            statusEl.textContent = `Uploaded ${src.filename} (${src.source_id})`;
            showToast(`Uploaded ${src.filename} (${src.source_id})`);
            fileInput.value = "";
            await refreshAll();
            document.getElementById("dialogue-source").value = src.source_id;
            resolve(src.source_id);
          } catch (err) {
            statusEl.textContent = "Upload error";
            showToast(String(err));
            resolve(null);
          }
        };
        xhr.onerror = () => {
          btn.disabled = false;
          pWrap.style.display = "none";
          statusEl.textContent = "Network error";
          showToast("Upload failed due to network error.");
          resolve(null);
        };
        xhr.send(file);
      });
    }

    async function viralIngestUrlAndAnalyze() {
      const sid = await viralIngestUrl();
      if (sid) await analyzeViralClips();
    }

    async function viralUploadAndAnalyze() {
      const sid = await viralUploadFile();
      if (sid) await analyzeViralClips();
    }

    async function resolveViralSourceId() {
      const urlVal = (document.getElementById("viral-url").value || "").trim();
      if (urlVal) return await viralIngestUrl();
      const fileInput = document.getElementById("viral-file");
      if (fileInput && fileInput.files && fileInput.files[0]) {
        return await viralUploadFile();
      }
      return document.getElementById("dialogue-source").value || null;
    }

    window._viralProgressTimer = null;
    window._viralTrackedJobIds = [];

    function startViralProgress(stages) {
      if (window._viralProgressTimer) clearInterval(window._viralProgressTimer);
      const box = document.getElementById("viral-progress-box");
      const stageEl = document.getElementById("viral-progress-stage");
      const pctEl = document.getElementById("viral-progress-pct");
      const barEl = document.getElementById("viral-progress-bar");
      box.style.display = "block";
      let pct = 8;
      let stepIdx = 0;
      const update = () => {
        stageEl.textContent = stages[Math.min(stepIdx, stages.length - 1)];
        pctEl.textContent = `${Math.round(pct)}%`;
        barEl.style.width = `${Math.round(pct)}%`;
      };
      update();
      window._viralProgressTimer = setInterval(() => {
        if (pct < 88) {
          pct += Math.max(1.5, (90 - pct) * 0.12);
          if (pct > 25 && stepIdx < 1) stepIdx = 1;
          if (pct > 52 && stepIdx < 2) stepIdx = 2;
          if (pct > 74 && stepIdx < 3) stepIdx = 3;
          update();
        }
      }, 600);
    }

    function stopViralProgress(finalStage, finalPct, keepVisible) {
      if (window._viralProgressTimer) {
        clearInterval(window._viralProgressTimer);
        window._viralProgressTimer = null;
      }
      const box = document.getElementById("viral-progress-box");
      const stageEl = document.getElementById("viral-progress-stage");
      const pctEl = document.getElementById("viral-progress-pct");
      const barEl = document.getElementById("viral-progress-bar");
      stageEl.textContent = finalStage;
      pctEl.textContent = `${Math.round(finalPct)}%`;
      barEl.style.width = `${Math.round(finalPct)}%`;
      if (!keepVisible) {
        setTimeout(() => {
          if (!window._viralProgressTimer && !window._viralTrackedJobIds.length) {
            box.style.display = "none";
          }
        }, 2200);
      }
    }

    function renderViralProgressJobs(jobs) {
      const ids = window._viralTrackedJobIds || [];
      const container = document.getElementById("viral-progress-jobs");
      if (!container || !ids.length) return;
      const tracked = ids.map(id => (jobs || []).find(j => j.job_id === id)).filter(Boolean);
      if (!tracked.length) return;
      const box = document.getElementById("viral-progress-box");
      box.style.display = "block";
      const totalPct = tracked.reduce((acc, j) => {
        if (["ready_for_review", "pending_approval", "approved", "published"].includes(j.status)) return acc + 100;
        return acc + Number(j.progress_pct || 0);
      }, 0) / tracked.length;
      const doneCount = tracked.filter(j => ["ready_for_review", "pending_approval", "approved", "published"].includes(j.status)).length;
      const failCount = tracked.filter(j => ["failed", "cancelled"].includes(j.status)).length;
      if (!window._viralProgressTimer) {
        document.getElementById("viral-progress-stage").textContent =
          doneCount + failCount >= tracked.length
            ? `Finished ${doneCount}/${tracked.length} viral clip(s)`
            : `Rendering viral clips (${doneCount}/${tracked.length} complete)...`;
        document.getElementById("viral-progress-pct").textContent = `${Math.round(totalPct)}%`;
        document.getElementById("viral-progress-bar").style.width = `${Math.round(totalPct)}%`;
      }
      container.innerHTML = tracked.map(j => {
        const pct = ["ready_for_review", "pending_approval", "approved", "published"].includes(j.status) ? 100 : Math.round(j.progress_pct || 0);
        const eta = j.status === "rendering" ? ` · ${computeEtaText(j)}` : "";
        return `<div style="padding:7px 10px;border-radius:8px;background:rgba(8,13,28,0.75);border:1px solid var(--border);">
          <div style="display:flex;justify-content:space-between;align-items:center;gap:8px;font-size:12px;margin-bottom:4px;">
            <span><strong>${escHtml(j.title)}</strong> <span class="badge b-${j.status}">${j.status.replaceAll("_", " ")}</span></span>
            <span class="mono">${escHtml(j.progress_stage || j.status)}${eta} (${pct}%)</span>
          </div>
          <div style="height:6px;background:rgba(15,23,42,0.9);border-radius:999px;overflow:hidden;">
            <div class="${j.status === "rendering" ? "shimmer-bar" : ""}" style="height:100%;width:${pct}%;background:linear-gradient(90deg,#06b6d4,#3b82f6);transition:width 0.3s;"></div>
          </div>
        </div>`;
      }).join("");
    }

    async function analyzeViralClips() {
      const sourceId = await resolveViralSourceId();
      const query = document.getElementById("dialogue-query").value.trim() || null;
      const minSec = Number(document.getElementById("viral-min-sec").value || 6);
      const maxSec = Number(document.getElementById("viral-max-sec").value || 25);
      const includeScenes = document.getElementById("viral-scene-detect").checked;
      const refreshComments = document.getElementById("viral-refresh-comments").checked;
      const statusEl = document.getElementById("dialogue-status");
      const outEl = document.getElementById("dialogue-results");
      const btn = document.getElementById("viral-analyze-btn");
      if (!sourceId) {
        showToast("Paste a YouTube URL, upload a video, or pick a source first.");
        return;
      }
      btn.disabled = true;
      statusEl.textContent = "Analyzing comments, heatmap, dialogue & scenes...";
      startViralProgress([
        "Scanning YouTube comments, likes & heatmap...",
        "Transcribing spoken dialogue (Whisper)...",
        "Detecting action scenes & audio spikes (FFmpeg)...",
        "Scoring & ranking top viral moments...",
      ]);
      try {
        const res = await fetch(`/api/sources/${sourceId}/analyze_viral`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            query,
            max_clips: 10,
            min_clip_sec: minSec,
            max_clip_sec: maxSec,
            include_scene_detection: includeScenes,
            refresh_comments: refreshComments,
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          statusEl.textContent = "Analysis failed";
          stopViralProgress(`Analysis failed: ${data.error || res.status}`, 0, false);
          showToast(`Error: ${data.error || res.status}`);
          return;
        }
        renderViralEngagement(data.video_engagement, data.top_comments);
        window._viralMoments = data.moments || [];
        statusEl.textContent = `${data.moment_count || 0} viral moment(s)`;
        stopViralProgress(`Found ${data.moment_count || 0} viral moment(s)`, 100, false);
        if (!window._viralMoments.length) {
          outEl.innerHTML = `<div style="color:var(--muted);font-size:13px;">No viral highlights detected. Try clearing the filter or enabling Scene Detection.</div>`;
          return;
        }
        outEl.innerHTML = window._viralMoments.map((m, idx) => `
          <div class="act-item" style="display:flex;justify-content:space-between;align-items:flex-start;gap:14px;margin-bottom:8px;flex-wrap:wrap;">
            <div style="flex:1;min-width:260px;">
              <div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:4px;">
                <span class="badge b-approved">Score ${m.viral_score}/100</span>
                <span class="mono" style="color:var(--cyan)">[${m.start_sec}s → ${m.end_sec}s · ${m.duration_sec}s]</span>
                ${(m.signals || []).map(s => `<span class="badge b-ready_for_review">${escHtml(s)}</span>`).join("")}
              </div>
              ${m.dialogue_text ? `<div style="margin-bottom:4px;font-weight:600;">"${escHtml(m.dialogue_text)}"</div>` : ""}
              <div style="font-size:12px;color:var(--muted);">Hook: ${escHtml(m.hook_text)} · ${escHtml(m.reason)}</div>
              ${(m.matching_comments || []).map(c => `<div style="font-size:11px;color:#93c5fd;margin-top:3px;">&#128172; (${Number(c.likes || 0).toLocaleString()} likes) "${escHtml(c.text)}"</div>`).join("")}
            </div>
            <div style="display:flex;gap:8px;flex-wrap:wrap;align-items:center;">
              <button class="btn" onclick="clipViralMoment('${sourceId}', ${idx})">Clip &amp; Render</button>
              <button class="btn btn-sec" onclick="sendMomentToStudio('${sourceId}', ${idx})">Send to Edit Studio</button>
            </div>
          </div>
        `).join("");
      } catch (err) {
        statusEl.textContent = "Analysis error";
        stopViralProgress("Analysis error", 0, false);
        showToast(String(err));
      } finally {
        btn.disabled = false;
      }
    }

    async function autoExtractViralClips() {
      const sourceId = await resolveViralSourceId();
      const btn = document.getElementById("viral-extract-btn");
      const statusEl = document.getElementById("dialogue-status");
      if (!sourceId) {
        showToast("Paste a YouTube URL, upload a video, or pick a source first.");
        return;
      }
      btn.disabled = true;
      window._viralTrackedJobIds = [];
      document.getElementById("viral-progress-jobs").innerHTML = "";
      statusEl.textContent = "Extracting & queuing top viral clips...";
      startViralProgress([
        "Analyzing YouTube comments, likes & heatmap...",
        "Transcribing dialogue (Whisper)...",
        "Detecting viral action scenes & audio peaks...",
        "Queuing top viral clips for rendering...",
      ]);
      try {
        const res = await fetch(`/api/sources/${sourceId}/extract_viral`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            top_n: Number(document.getElementById("viral-top-n").value || 3),
            output_profile: document.getElementById("viral-profile").value,
            query: document.getElementById("dialogue-query").value.trim() || null,
            min_clip_sec: Number(document.getElementById("viral-min-sec").value || 6),
            max_clip_sec: Number(document.getElementById("viral-max-sec").value || 25),
            auto_caption: document.getElementById("viral-caption").checked,
            word_highlight: document.getElementById("viral-karaoke").checked,
            smart_crop: document.getElementById("viral-facecrop").checked,
            vertical_layout: document.getElementById("viral-layout").value || "crop",
            audio_normalize: document.getElementById("viral-norm").checked,
            add_hook_overlay: document.getElementById("viral-hook").checked,
            include_scene_detection: document.getElementById("viral-scene-detect").checked,
            refresh_comments: document.getElementById("viral-refresh-comments").checked,
            auto_render: true,
          }),
        });
        const data = await res.json();
        if (!res.ok) {
          statusEl.textContent = "Extraction failed";
          stopViralProgress(`Extraction failed: ${data.error || res.status}`, 0, false);
          showToast(`Error: ${data.error || res.status}`);
          return;
        }
        renderViralEngagement(data.video_engagement, []);
        window._viralTrackedJobIds = (data.jobs || []).map(j => j.job_id);
        statusEl.textContent = `Queued ${data.extracted_count || 0} viral clip(s)`;
        stopViralProgress(`Queued ${data.extracted_count || 0} viral clip(s) — rendering live...`, 10, true);
        showToast(`Queued ${data.extracted_count || 0} viral clip(s) for rendering`);
        await refreshAll();
      } catch (err) {
        statusEl.textContent = "Extraction error";
        stopViralProgress("Extraction error", 0, false);
        showToast(String(err));
      } finally {
        btn.disabled = false;
      }
    }

    async function clipViralMoment(sourceId, idx) {
      const m = (window._viralMoments || [])[idx];
      if (!m) return;
      const profile = document.getElementById("viral-profile").value;
      const ops = [{ op: "trim", start_sec: m.start_sec, end_sec: m.end_sec }];
      if (document.getElementById("viral-norm").checked) ops.push({ op: "audio_normalize", target_i: -14.0 });
      if (document.getElementById("viral-hook").checked && m.hook_text) {
        ops.push({ op: "text_overlay", text: String(m.hook_text).slice(0, 120), position: "top" });
      }
      const vLayout = document.getElementById("viral-layout").value || "crop";
      if (document.getElementById("viral-facecrop").checked || vLayout !== "crop") {
        ops.push({ op: "smart_crop", enabled: document.getElementById("viral-facecrop").checked, layout: vLayout });
      }
      if (document.getElementById("viral-caption").checked) {
        ops.push({ op: "auto_caption", word_highlight: document.getElementById("viral-karaoke").checked });
      }
      const res = await fetch("/api/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: m.title_suggestion || `Viral #${idx + 1} (${m.start_sec}s-${m.end_sec}s)`,
          source_ids: [sourceId],
          output_profile: profile,
          operations: ops,
          auto_render: true,
        }),
      });
      const data = await res.json();
      if (res.ok && data.job) {
        showToast(`Started rendering ${data.job.job_id}`);
        await refreshAll();
      } else {
        showToast(`Clip error: ${data.error || res.status}`);
      }
    }

    function sendMomentToStudio(sourceId, idx) {
      const m = (window._viralMoments || [])[idx];
      if (!m) return;
      const studioBtn = document.getElementById("nav-tab-studio");
      switchTab("studio", studioBtn);
      document.getElementById("builder-source").value = sourceId;
      document.getElementById("builder-start").value = m.start_sec;
      document.getElementById("builder-end").value = m.end_sec;
      document.getElementById("builder-hook").value = m.hook_text || "";
      document.getElementById("builder-profile").value = document.getElementById("viral-profile").value;
      updateBuilderPreview();
      const video = document.getElementById("builder-preview-video");
      if (video) {
        setTimeout(() => { try { video.currentTime = Number(m.start_sec || 0); } catch (e) {} }, 150);
      }
      showToast(`Loaded moment [${m.start_sec}s-${m.end_sec}s] into Edit Studio`);
    }

    async function findDialogueMoments() {
      const sourceId = document.getElementById("dialogue-source").value;
      const query = document.getElementById("dialogue-query").value.trim();
      const padding = Number(document.getElementById("dialogue-padding").value || 2);
      const statusEl = document.getElementById("dialogue-status");
      const outEl = document.getElementById("dialogue-results");
      const btn = document.getElementById("dialogue-search-btn");
      if (!sourceId) {
        showToast("Ingest or upload a video first.");
        return;
      }
      btn.disabled = true;
      statusEl.textContent = "Transcribing / searching...";
      try {
        const res = await fetch(`/api/sources/${sourceId}/find_dialogue`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ query: query || null, padding_sec: padding, limit: 8 }),
        });
        const data = await res.json();
        if (!res.ok) {
          statusEl.textContent = "Search failed";
          showToast(`Error: ${data.error || res.status}`);
          return;
        }
        statusEl.textContent = `${data.match_count} match(es)`;
        if (!data.matches.length) {
          outEl.innerHTML = `<div style="color:var(--muted);font-size:13px;">No matching spoken dialogue found.</div>`;
          return;
        }
        outEl.innerHTML = data.matches.map((m, idx) => `
          <div class="act-item" style="display:flex;justify-content:space-between;align-items:center;gap:12px;margin-bottom:6px;">
            <div>
              <div class="mono" style="color:var(--cyan)">[${m.start_sec}s → ${m.end_sec}s] (score: ${m.score})</div>
              <div>"${m.text}"</div>
            </div>
            <button class="btn" onclick="clipDialogueMoment('${sourceId}', ${m.start_sec}, ${m.end_sec}, ${idx})">Clip &amp; Render</button>
          </div>
        `).join("");
      } catch (err) {
        statusEl.textContent = "Search error";
        showToast(String(err));
      } finally {
        btn.disabled = false;
      }
    }

    async function clipDialogueMoment(sourceId, startSec, endSec, idx) {
      const profile = document.getElementById("upload-profile").value;
      const captionChecked = document.getElementById("upload-autocaption").checked;
      const voiceChecked = document.getElementById("upload-voiceclone").checked;
      const scriptText = document.getElementById("voice-script-input").value.trim() || null;
      const ops = [{ op: "trim", start_sec: startSec, end_sec: endSec }];
      if (voiceChecked) ops.push({ op: "voice_clone", script_text: scriptText });
      if (captionChecked) ops.push({ op: "auto_caption" });
      const res = await fetch("/api/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: `Viral Clip #${idx + 1} (${startSec}s-${endSec}s)`,
          source_ids: [sourceId],
          output_profile: profile,
          operations: ops,
          auto_render: true,
        }),
      });
      const data = await res.json();
      if (res.ok && data.job) {
        showToast(`Started clipping ${data.job.job_id}`);
        await refreshAll();
      } else {
        showToast(`Clip error: ${data.error || res.status}`);
      }
    }

    function renderKPIs(s) {
      const items = [
        ["Active Rendering", s.rendering || 0],
        ["Pending Approval", s.pending_approval || 0],
        ["Ready for Review", s.ready_for_review || 0],
        ["Published", s.published || 0],
        ["Total Jobs", s.total_jobs || 0],
        ["Ingested Sources", s.total_sources || 0],
      ];
      document.getElementById("kpis").innerHTML = items.map(([k, v]) =>
        `<div class="kpi"><div class="kpi-label">${k}</div><div class="kpi-val">${v}</div></div>`
      ).join("");
    }

    function fmtDur(sec) {
      if (sec === null || sec === undefined || isNaN(sec)) return "";
      const s = Math.max(0, Math.round(sec));
      const m = Math.floor(s / 60);
      const r = s % 60;
      return m > 0 ? `${m}m ${r}s` : `${r}s`;
    }

    function computeEtaText(j) {
      const pct = j.progress_pct || 0;
      const started = j.render_started_at ? Date.parse(j.render_started_at) : null;
      const updated = j.updated_at ? Date.parse(j.updated_at) : null;
      const elapsedSec = started ? Math.max(0, (Date.now() - started) / 1000) : null;
      const sinceUpdateSec = updated ? Math.max(0, (Date.now() - updated) / 1000) : 0;

      let etaSec = null;
      if (pct >= 2 && pct < 100) {
        const dynamicEta = elapsedSec !== null ? (elapsedSec * (100 - pct) / pct) : null;
        if (j.eta_sec !== null && j.eta_sec !== undefined) {
          const countedDown = j.eta_sec - sinceUpdateSec;
          etaSec = countedDown >= 2 ? countedDown : dynamicEta;
        } else {
          etaSec = dynamicEta;
        }
      }
      const parts = [];
      if (elapsedSec !== null) parts.push(`elapsed ${fmtDur(elapsedSec)}`);
      if (etaSec !== null && etaSec !== undefined && pct >= 2) {
        parts.push(`ETA ~${fmtDur(Math.max(1, etaSec))}`);
      } else {
        parts.push("estimating ETA...");
      }
      return parts.join(" · ");
    }

    function renderJobs(jobs) {
      hasActiveRender = jobs.some(j => j.status === "rendering");
      const filtered = activeJobFilter === "all" ? jobs : jobs.filter(j => j.status === activeJobFilter);
      document.getElementById("jobs-count").textContent = `${filtered.length}/${jobs.length}`;
      const tbody = document.getElementById("jobs-tbody");
      if (!filtered.length) {
        tbody.innerHTML = `<tr><td colspan="5" style="color:var(--muted);">No matching jobs.</td></tr>`;
        return;
      }
      tbody.innerHTML = filtered.map(j => {
        const pct = Math.round(j.progress_pct || 0);
        const isRendering = j.status === "rendering";
        const isPaused = j.status === "paused";
        const rowControls = isRendering
          ? `<div style="display:flex;gap:6px;margin-top:5px;" onclick="event.stopPropagation()"><button class="btn btn-sec" style="padding:3px 8px;font-size:10px;" onclick="jobAction('${j.job_id}','pause')">Pause</button><button class="btn btn-red" style="padding:3px 8px;font-size:10px;" onclick="jobAction('${j.job_id}','cancel')">Cancel</button></div>`
          : (isPaused
              ? `<div style="display:flex;gap:6px;margin-top:5px;" onclick="event.stopPropagation()"><button class="btn btn-green" style="padding:3px 8px;font-size:10px;" onclick="jobAction('${j.job_id}','resume')">Resume</button><button class="btn btn-red" style="padding:3px 8px;font-size:10px;" onclick="jobAction('${j.job_id}','cancel')">Cancel</button></div>`
              : "");
        const progressHtml = (isRendering || isPaused)
          ? `<div style="margin-top:6px;min-width:165px;"><div style="height:6px;background:rgba(15,23,42,0.9);border-radius:999px;overflow:hidden;"><div class="${isRendering ? 'shimmer-bar' : ''}" style="height:100%;width:${pct}%;${isPaused ? 'background:#22d3ee;' : ''}transition:width 0.25s;"></div></div><div class="mono" style="font-size:11px;color:#60a5fa;margin-top:3px;">${pct}% · ${j.progress_stage || (isPaused ? "Paused" : "Rendering")}</div><div class="mono" style="font-size:10px;color:var(--muted);">${isPaused ? "Paused by user" : computeEtaText(j)}</div>${rowControls}</div>`
          : (pct > 0 ? `<div class="mono" style="font-size:11px;color:var(--muted);margin-top:2px;">${pct}%</div>` : "");
        return `
        <tr class="clickable" onclick="selectJob('${j.job_id}')">
          <td><strong>${j.title}</strong><div class="mono" style="color:var(--muted)">${j.job_id}</div></td>
          <td class="mono">${j.output_profile}</td>
          <td><span class="badge b-${j.status}">${j.status.replaceAll("_", " ")}</span>${progressHtml}</td>
          <td>${(j.operations || []).length}</td>
          <td class="mono">${fmtTime(j.updated_at)}</td>
        </tr>`;
      }).join("");
      hasActiveRender = jobs.some(j => j.status === "rendering");
    }

    function renderActivity(events) {
      document.getElementById("act-count").textContent = `${events.length} events`;
      const list = document.getElementById("activity-list");
      if (!events.length) {
        list.innerHTML = `<div style="color:var(--muted);font-size:13px;">No activity recorded yet.</div>`;
        return;
      }
      list.innerHTML = events.map(e => `
        <div class="act-item">
          <div class="act-meta">
            <span class="mono">[${e.category.toUpperCase()}] ${e.job_id || ""}</span>
            <span>${fmtTime(e.created_at)}</span>
          </div>
          <div>${e.message}</div>
        </div>
      `).join("");
    }

    async function selectJob(jobId) {
      selectedJobId = jobId;
      const res = await fetch(`/api/jobs/${jobId}`);
      if (!res.ok) return;
      const data = await res.json();
      renderInspector(data.job);
    }

    function closeInspector() {
      selectedJobId = null;
      lastInspectedSig = null;
      document.getElementById("inspector-card").style.display = "none";
    }

    function renderInspector(job) {
      const sig = `${job.job_id}:${job.status}:${job.progress_pct}:${job.progress_stage}:${job.updated_at}:${(job.artifacts || []).length}`;
      if (sig === lastInspectedSig) return;
      lastInspectedSig = sig;
      const card = document.getElementById("inspector-card");
      card.style.display = "block";
      document.getElementById("insp-title").textContent = `Job Inspector — ${job.title} (${job.job_id})`;

      const videos = (job.artifacts || []).filter(a => a.kind.startsWith("video_"));
      const thumbs = (job.artifacts || []).filter(a => a.kind === "thumbnail");
      const actions = [];
      const hasAutoCaption = (job.operations || []).some(op => op.op === "auto_caption");
      const hasVoiceClone = (job.operations || []).some(op => op.op === "voice_clone");
      const srtArt = (job.artifacts || []).find(a => a.kind === "subtitles_srt");
      const socialArt = (job.artifacts || []).find(a => a.kind === "social_kit");
      const socialMeta = (socialArt && socialArt.metadata) || null;
      if (job.status === "rendering") {
        actions.push(`<button class="btn btn-sec" onclick="jobAction('${job.job_id}','pause')">Pause</button>`);
        actions.push(`<button class="btn btn-red" onclick="jobAction('${job.job_id}','cancel')">Cancel</button>`);
      }
      if (job.status === "paused") {
        actions.push(`<button class="btn btn-green" onclick="jobAction('${job.job_id}','resume')">Resume</button>`);
        actions.push(`<button class="btn btn-red" onclick="jobAction('${job.job_id}','cancel')">Cancel</button>`);
      }
      if (["failed", "cancelled", "draft"].includes(job.status)) {
        actions.push(`<button class="btn" onclick="jobAction('${job.job_id}','retry')">Retry Render</button>`);
      }
      if (["draft", "ready_for_review", "rejected", "failed"].includes(job.status) && !hasAutoCaption) {
        actions.push(`<button class="btn btn-sec" onclick="jobAction('${job.job_id}','auto_caption')">Add Auto-Caption &amp; Re-render</button>`);
      }
      if (["draft", "ready_for_review", "rejected", "failed"].includes(job.status) && !hasVoiceClone) {
        actions.push(`<button class="btn btn-sec" onclick="jobAction('${job.job_id}','voice_clone')">Replace with AI Voice &amp; Re-render</button>`);
      }
      if (srtArt) {
        actions.push(`<a class="btn btn-sec" style="text-decoration:none;" href="/api/files?path=${encodeURIComponent(srtArt.path)}" download="captions.srt">Download .SRT</a>`);
      }
      if ((job.artifacts || []).length > 0) {
        actions.push(`<a class="btn btn-sec" style="text-decoration:none;" href="/api/jobs/${job.job_id}/bundle.zip" download="${job.job_id}_bundle.zip">Download Bundle (.ZIP)</a>`);
      }
      if (job.status === "ready_for_review" || job.status === "rejected") {
        actions.push(`<button class="btn" onclick="jobAction('${job.job_id}','request_approval')">Request Approval</button>`);
      }
      if (job.status === "pending_approval") {
        actions.push(`<button class="btn btn-green" onclick="jobAction('${job.job_id}','approve')">Approve</button>`);
        actions.push(`<button class="btn btn-red" onclick="jobAction('${job.job_id}','reject')">Reject</button>`);
      }
      if (job.status === "approved") {
        actions.push(`<button class="btn btn-sec" onclick="jobAction('${job.job_id}','publish_dry')">Publish (Dry Run)</button>`);
        actions.push(`<button class="btn btn-green" onclick="jobAction('${job.job_id}','publish')">Publish Release</button>`);
      }

      document.getElementById("insp-body").innerHTML = `
        <div style="display:flex; gap:10px; align-items:center; flex-wrap:wrap; margin-bottom:12px;">
          <span class="badge b-${job.status}">${job.status.replaceAll("_", " ")}</span>
          <span class="mono">Profile: ${job.output_profile}</span>
          ${job.approval_id ? `<span class="mono">Approval: ${job.approval_id}</span>` : ""}
          ${actions.join("")}
        </div>
        ${job.status === "rendering" ? `<div style="margin-bottom:12px;"><div style="display:flex;justify-content:space-between;font-size:12px;margin-bottom:4px;"><span>${job.progress_stage || "Rendering"} (${computeEtaText(job)})</span><span class="mono">${Math.round(job.progress_pct || 0)}%</span></div><div style="height:8px;background:rgba(15,23,42,0.9);border-radius:999px;overflow:hidden;"><div class="shimmer-bar" style="height:100%;width:${Math.round(job.progress_pct || 0)}%;transition:width 0.25s;"></div></div></div>` : ""}
        ${job.error ? `<div style="color:var(--red);margin-bottom:10px;">Error: ${job.error}</div>` : ""}
        <div><strong>Artifacts (${(job.artifacts || []).length}):</strong></div>
        <ul>
          ${(job.artifacts || []).map(a => `<li class="mono">${a.kind}: <a href="/api/files?path=${encodeURIComponent(a.path)}" target="_blank" style="color:#60a5fa">${a.path}</a> (${(a.size_bytes/1024).toFixed(1)} KB)</li>`).join("")}
        </ul>
        ${videos.length ? `<div style="margin-top:12px;"><strong>Rendered Video Preview:</strong><div style="display:flex;gap:14px;flex-wrap:wrap;margin-top:8px;">${videos.map(v => `<div><div class="mono" style="margin-bottom:4px;color:var(--muted)">${v.kind} (${v.metadata?.width || ''}x${v.metadata?.height || ''})</div><video controls preload="metadata" style="max-width:340px;max-height:360px;border-radius:10px;border:1px solid var(--border);background:#000;box-shadow:0 12px 26px rgba(0,0,0,0.5)" src="/api/files?path=${encodeURIComponent(v.path)}"></video></div>`).join("")}</div></div>` : ""}
        ${thumbs.length ? `<div style="margin-top:12px;"><strong>Preview Thumbnails:</strong><div class="thumbs">${thumbs.map(t => {
          const url = `/api/files?path=${encodeURIComponent(t.path)}`;
          const label = (t.metadata && t.metadata.for_rendition) ? t.metadata.for_rendition.replace("video_", "") : t.kind;
          const dims = (t.metadata && t.metadata.width && t.metadata.height) ? `${t.metadata.width}x${t.metadata.height}` : "";
          return `<div class="thumb-card"><a href="${url}" target="_blank" title="Open full-resolution thumbnail"><img src="${url}" alt="${label} thumbnail" loading="lazy" /></a><div class="thumb-meta"><span class="mono">${label}${dims ? ` (${dims})` : ""}</span><a href="${url}" download="${label}_thumb.jpg" style="color:#60a5fa;text-decoration:none;">Download</a></div></div>`;
        }).join("")}</div></div>` : ""}
        ${socialMeta ? `<div style="margin-top:14px;padding:12px;border-radius:10px;background:rgba(15,23,42,0.7);border:1px solid var(--border);">
          <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;">
            <strong>Social Kit (Chapters, Viral Titles &amp; Copy)</strong>
            <button type="button" class="btn btn-sec" style="padding:4px 10px;font-size:11px;" onclick='navigator.clipboard.writeText(${JSON.stringify(socialMeta.youtube_description || "")});showToast("Copied YouTube description!");'>Copy YouTube Description</button>
          </div>
          <div style="font-size:12px;margin-bottom:6px;"><strong>Viral Hook Titles:</strong> ${(socialMeta.viral_titles || []).map(t => `<span class="badge b-ready_for_review" style="margin:2px;">${t}</span>`).join(" ")}</div>
          <div style="font-size:12px;margin-bottom:6px;"><strong>Hashtags:</strong> <span class="mono">${(socialMeta.hashtags || []).join(" ")}</span></div>
          <div style="font-size:12px;"><strong>Chapters:</strong><pre class="mono" style="margin:4px 0 0;white-space:pre-wrap;color:var(--muted);">${(socialMeta.chapters || []).map(c => c.time + " " + c.label).join("\\n")}</pre></div>
        </div>` : ""}
      `;
    }

    async function jobAction(jobId, action) {
      let body = {};
      if (action === "approve") {
        const reviewer = prompt("Reviewer name:", "abhay");
        if (!reviewer) return;
        body = { reviewer, notes: "Approved via dashboard" };
      } else if (action === "reject") {
        const reviewer = prompt("Reviewer name:", "abhay");
        const reason = prompt("Rejection reason:", "Needs adjustment");
        if (!reviewer || !reason) return;
        body = { reviewer, reason };
      } else if (action === "voice_clone") {
        const script = prompt("Optional custom AI voice script (leave blank to auto-transcribe spoken dialogue):", "");
        if (script === null) return;
        body = { script_text: script.trim() || null };
      }
      const res = await fetch(`/api/jobs/${jobId}/${action}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await res.json();
      if (!res.ok) {
        showToast(`Error: ${data.error || "Action failed"}`);
      } else {
        showToast(`Action '${action}' completed.`);
        await refreshAll();
      }
    }

    async function loadConfig() {
      const res = await fetch("/api/config");
      const cfg = await res.json();
      document.getElementById("cfg-path").textContent = cfg.config_file || "";
      document.getElementById("cfg-roots").value = (cfg.allowed_local_roots || []).join(", ");
      document.getElementById("cfg-release").value = cfg.release_dir || "";
      document.getElementById("cfg-webhook").value = cfg.webhook_url || "";
      document.getElementById("cfg-ffmpeg-timeout").value = cfg.ffmpeg_timeout_sec;
      document.getElementById("cfg-max-dl").value = cfg.max_download_mb;
      document.getElementById("cfg-dl-timeout").value = cfg.download_timeout_sec;
      document.getElementById("cfg-llm-url").value = cfg.llm_base_url || "";
      document.getElementById("cfg-llm-model").value = cfg.llm_model || "llama3.2";
      document.getElementById("cfg-llm-key").value = "";
      document.getElementById("cfg-private-urls").checked = !!cfg.allow_private_urls;
    }

    async function saveConfig(e) {
      e.preventDefault();
      const payload = {
        allowed_local_roots: document.getElementById("cfg-roots").value.split(",").map(s => s.trim()).filter(Boolean),
        release_dir: document.getElementById("cfg-release").value.trim(),
        webhook_url: document.getElementById("cfg-webhook").value.trim() || null,
        ffmpeg_timeout_sec: Number(document.getElementById("cfg-ffmpeg-timeout").value),
        max_download_mb: Number(document.getElementById("cfg-max-dl").value),
        download_timeout_sec: Number(document.getElementById("cfg-dl-timeout").value),
        llm_base_url: document.getElementById("cfg-llm-url").value.trim() || null,
        llm_model: document.getElementById("cfg-llm-model").value.trim() || "llama3.2",
        llm_api_key: document.getElementById("cfg-llm-key").value.trim() || null,
        allow_private_urls: document.getElementById("cfg-private-urls").checked,
      };
      const res = await fetch("/api/config", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = await res.json();
      if (!res.ok) {
        showToast(`Config error: ${data.error}`);
      } else {
        showToast("Configuration saved & applied.");
      }
    }

    function uploadSelectedVideo() {
      const input = document.getElementById("video-file");
      const file = input.files && input.files[0];
      if (!file) {
        showToast("Please select a video file first.");
        return;
      }
      uploadFile(file);
    }

    function uploadFile(file) {
      const btn = document.getElementById("upload-btn");
      const statusEl = document.getElementById("upload-status");
      const wrap = document.getElementById("upload-progress-wrap");
      const bar = document.getElementById("upload-progress-bar");
      btn.disabled = true;
      wrap.style.display = "block";
      bar.style.width = "0%";
      statusEl.textContent = `Uploading ${file.name}...`;

      const xhr = new XMLHttpRequest();
      xhr.open("POST", "/api/upload", true);
      xhr.setRequestHeader("X-Filename", encodeURIComponent(file.name));
      xhr.upload.onprogress = (e) => {
        if (e.lengthComputable) {
          const pct = Math.round((e.loaded / e.total) * 100);
          bar.style.width = pct + "%";
          statusEl.textContent = `Uploading ${file.name} (${pct}%)`;
        }
      };
      xhr.onload = async () => {
        btn.disabled = false;
        try {
          const data = JSON.parse(xhr.responseText || "{}");
          if (xhr.status >= 400) {
            statusEl.textContent = "Upload failed";
            showToast(`Upload error: ${data.error || xhr.status}`);
            return;
          }
          const src = data.source;
          statusEl.textContent = `${data.status}: ${src.source_id}`;
          showToast(`Uploaded ${src.filename} (${src.source_id})`);
          inputReset();

          await maybeCreateJob(src);
          await refreshAll();
        } catch (err) {
          statusEl.textContent = "Upload error";
          showToast(String(err));
        }
      };
      xhr.onerror = () => {
        btn.disabled = false;
        statusEl.textContent = "Network error";
        showToast("Upload failed due to network error.");
      };
      xhr.send(file);
    }

    async function maybeCreateJob(src) {
      if (!document.getElementById("upload-autorender").checked) return;
      if (/\\.(mp3|wav|m4a|aac|flac|ogg|png|jpg|jpeg|webp)$/i.test(src.filename || "")) return;
      const ytTitle = src.probe && src.probe.youtube && src.probe.youtube.title;
      const title = document.getElementById("upload-title").value.trim() || ytTitle || src.filename;
      const profile = document.getElementById("upload-profile").value;
      const ops = [];
      const scriptText = document.getElementById("voice-script-input").value.trim() || null;
      const hookText = document.getElementById("upload-hook").value.trim();
      const dubLang = document.getElementById("upload-dub-lang").value;
      const colorPreset = document.getElementById("upload-color").value;
      if (colorPreset && colorPreset !== "original") ops.push({ op: "color_preset", preset: colorPreset });
      if (document.getElementById("upload-nosilence").checked) ops.push({ op: "remove_silences" });
      if (document.getElementById("upload-norm").checked) ops.push({ op: "audio_normalize", target_i: -14.0 });
      if (hookText) {
        ops.push({
          op: "text_overlay",
          text: hookText,
          position: document.getElementById("upload-hook-pos").value,
        });
      }
      if (document.getElementById("upload-facecrop").checked) ops.push({ op: "smart_crop", enabled: true });
      if (document.getElementById("upload-voiceclone").checked || dubLang) {
        ops.push({
          op: "voice_clone",
          script_text: scriptText,
          target_language: dubLang || null,
        });
      }
      if (document.getElementById("upload-autocaption").checked) ops.push({ op: "auto_caption" });
      const jobRes = await fetch("/api/jobs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title,
          source_ids: [src.source_id],
          output_profile: profile,
          operations: ops,
          auto_render: true,
        }),
      });
      const jobData = await jobRes.json();
      if (jobRes.ok && jobData.job) {
        showToast(`Started rendering ${jobData.job.job_id}`);
      } else if (!jobRes.ok) {
        showToast(`Job error: ${jobData.error || jobRes.status}`);
      }
    }

    async function ingestUrl() {
      const urlInput = document.getElementById("ingest-url");
      const btn = document.getElementById("ingest-url-btn");
      const statusEl = document.getElementById("upload-status");
      const uri = urlInput.value.trim();
      if (!uri) {
        showToast("Please paste a YouTube or media URL first.");
        return;
      }
      btn.disabled = true;
      statusEl.textContent = "Ingesting URL...";
      try {
        const res = await fetch("/api/ingest", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ uri }),
        });
        const data = await res.json();
        if (!res.ok) {
          statusEl.textContent = "Ingest failed";
          showToast(`Ingest error: ${data.error || res.status}`);
          return;
        }
        const src = data.source;
        statusEl.textContent = `${data.status}: ${src.source_id}`;
        showToast(`Ingested ${src.filename} (${src.source_id})`);
        urlInput.value = "";
        await maybeCreateJob(src);
        await refreshAll();
      } catch (err) {
        statusEl.textContent = "Ingest error";
        showToast(String(err));
      } finally {
        btn.disabled = false;
      }
    }

    function inputReset() {
      document.getElementById("video-file").value = "";
      document.getElementById("upload-title").value = "";
      setTimeout(() => {
        document.getElementById("upload-progress-wrap").style.display = "none";
      }, 1500);
    }

    const dropZone = document.getElementById("drop-zone");
    dropZone.addEventListener("dragover", (e) => { e.preventDefault(); dropZone.classList.add("dragover"); });
    dropZone.addEventListener("dragleave", () => dropZone.classList.remove("dragover"));
    dropZone.addEventListener("drop", (e) => {
      e.preventDefault();
      dropZone.classList.remove("dragover");
      if (e.dataTransfer.files && e.dataTransfer.files[0]) {
        uploadFile(e.dataTransfer.files[0]);
      }
    });

    refreshAll();
    const evtSource = new EventSource("/api/events");
    evtSource.onmessage = () => refreshAll();
    evtSource.onerror = () => {
      document.getElementById("conn-label").textContent = "POLLING";
    };
    setInterval(() => {
      if (hasActiveRender) refreshAll();
    }, 1000);
    setInterval(refreshAll, 3000);
  </script>
</body>
</html>
"""
