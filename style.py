"""
style.py
TruthLayer AI's visual identity, kept out of app.py so the design system
is a single editable surface.

Direction: a "verification terminal" look - near-black ink background,
a violet-blue scan accent, monospace for data/claims (forensic readout
feel), geometric sans for headings. Status colors map 1:1 to verdicts
everywhere in the UI (badges, bars, card edges) so a user can scan the
whole report by color alone.
"""

STATUS_COLORS = {
    "Verified": "#2BD4A4",
    "Inaccurate": "#F4A93B",
    "False": "#FF5C5C",
}

CREDIBILITY_COLORS = {
    "High": "#2BD4A4",
    "Medium": "#F4A93B",
    "Low": "#8A96A8",
}


def inject_css() -> str:
    return """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@500;700&family=Inter:wght@400;500;600&family=JetBrains+Mono:wght@400;500;600&display=swap');

    :root {
        --tl-bg: #0A0E14;
        --tl-surface: #111720;
        --tl-surface-2: #161D29;
        --tl-border: #232C3A;
        --tl-text: #E7ECF3;
        --tl-text-muted: #8A96A8;
        --tl-accent: #6E5BFF;
        --tl-verified: #2BD4A4;
        --tl-inaccurate: #F4A93B;
        --tl-false: #FF5C5C;
    }

    .stApp {
        background:
            radial-gradient(ellipse 80% 50% at 50% -10%, rgba(110,91,255,0.18), transparent),
            var(--tl-bg);
        color: var(--tl-text);
        font-family: 'Inter', sans-serif;
    }

    h1, h2, h3 { font-family: 'Space Grotesk', sans-serif !important; letter-spacing: -0.01em; }

    section[data-testid="stSidebar"] {
        background: var(--tl-surface);
        border-right: 1px solid var(--tl-border);
    }

    .tl-hero {
        padding: 28px 32px;
        border-radius: 16px;
        background: linear-gradient(135deg, rgba(110,91,255,0.14), rgba(43,212,164,0.06));
        border: 1px solid var(--tl-border);
        margin-bottom: 22px;
        position: relative;
        overflow: hidden;
    }
    .tl-hero::after {
        content: "";
        position: absolute; left: 0; right: 0; bottom: 0; height: 2px;
        background: linear-gradient(90deg, transparent, var(--tl-accent), var(--tl-verified), transparent);
        animation: tl-scan 3.5s linear infinite;
        background-size: 200% 100%;
    }
    @keyframes tl-scan { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }

    .tl-eyebrow {
        font-family: 'JetBrains Mono', monospace;
        font-size: 12px; letter-spacing: 0.12em; text-transform: uppercase;
        color: var(--tl-accent); margin-bottom: 6px;
    }
    .tl-title { font-size: 30px; font-weight: 700; margin: 0 0 6px 0; color: var(--tl-text); }
    .tl-tagline { color: var(--tl-text-muted); font-size: 15px; margin: 0; }

    .tl-metric-card {
        background: var(--tl-surface);
        border: 1px solid var(--tl-border);
        border-radius: 12px;
        padding: 16px 18px;
        text-align: left;
    }
    .tl-metric-label {
        font-family: 'JetBrains Mono', monospace; font-size: 11px;
        text-transform: uppercase; letter-spacing: 0.08em; color: var(--tl-text-muted);
    }
    .tl-metric-value { font-size: 28px; font-weight: 700; font-family: 'Space Grotesk', sans-serif; margin-top: 4px; }

    .tl-claim-card {
        background: var(--tl-surface);
        border: 1px solid var(--tl-border);
        border-left: 3px solid var(--tl-card-color, var(--tl-accent));
        border-radius: 10px;
        padding: 14px 16px;
        margin-bottom: 10px;
    }
    .tl-claim-text {
        font-family: 'JetBrains Mono', monospace;
        font-size: 13.5px;
        color: var(--tl-text);
        line-height: 1.5;
    }

    .tl-badge {
        display: inline-flex; align-items: center; gap: 6px;
        font-family: 'JetBrains Mono', monospace; font-size: 11px; font-weight: 600;
        text-transform: uppercase; letter-spacing: 0.05em;
        padding: 3px 10px; border-radius: 999px;
        border: 1px solid var(--tl-badge-color, var(--tl-accent));
        color: var(--tl-badge-color, var(--tl-accent));
        background: color-mix(in srgb, var(--tl-badge-color, var(--tl-accent)) 12%, transparent);
    }
    .tl-badge-dot {
        width: 6px; height: 6px; border-radius: 50%;
        background: var(--tl-badge-color, var(--tl-accent));
        box-shadow: 0 0 6px var(--tl-badge-color, var(--tl-accent));
    }

    .tl-chip {
        font-family: 'JetBrains Mono', monospace; font-size: 10.5px;
        padding: 2px 8px; border-radius: 6px;
        border: 1px solid var(--tl-chip-color, var(--tl-text-muted));
        color: var(--tl-chip-color, var(--tl-text-muted));
    }

    .tl-bar-track { background: var(--tl-surface-2); border-radius: 999px; height: 8px; overflow: hidden; }
    .tl-bar-fill { height: 100%; border-radius: 999px; }

    .tl-source-row {
        padding: 8px 0; border-bottom: 1px solid var(--tl-border); font-size: 13px;
    }
    .tl-source-row a { color: var(--tl-text); text-decoration: none; }
    .tl-source-row a:hover { color: var(--tl-accent); }

    div[data-testid="stFileUploader"] {
        border: 1px dashed var(--tl-border);
        border-radius: 12px;
        padding: 6px;
        background: var(--tl-surface);
    }

    .stButton > button, .stDownloadButton > button {
        background: var(--tl-accent) !important;
        color: white !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
    }
    </style>
    """


def hero_block(app_name: str, tagline: str) -> str:
    return f"""
    <div class="tl-hero">
        <div class="tl-eyebrow">AI Fact-Verification Engine</div>
        <p class="tl-title">{app_name}</p>
        <p class="tl-tagline">{tagline}</p>
    </div>
    """


def metric_card(label: str, value, accent: str = "#6E5BFF") -> str:
    return f"""
    <div class="tl-metric-card">
        <div class="tl-metric-label">{label}</div>
        <div class="tl-metric-value" style="color:{accent};">{value}</div>
    </div>
    """


def status_badge(status: str) -> str:
    color = STATUS_COLORS.get(status, "#6E5BFF")
    return (
        f'<span class="tl-badge" style="--tl-badge-color:{color};">'
        f'<span class="tl-badge-dot"></span>{status}</span>'
    )


def credibility_chip(level: str) -> str:
    color = CREDIBILITY_COLORS.get(level, "#8A96A8")
    return f'<span class="tl-chip" style="--tl-chip-color:{color};">{level} credibility</span>'


def confidence_bar(confidence: int, status: str) -> str:
    color = STATUS_COLORS.get(status, "#6E5BFF")
    confidence = max(0, min(100, int(confidence)))
    return f"""
    <div style="display:flex; align-items:center; gap:10px;">
        <div class="tl-bar-track" style="flex:1;">
            <div class="tl-bar-fill" style="width:{confidence}%; background:{color};"></div>
        </div>
        <span style="font-family:'JetBrains Mono',monospace; font-size:12px; color:{color}; min-width:38px;">{confidence}%</span>
    </div>
    """
