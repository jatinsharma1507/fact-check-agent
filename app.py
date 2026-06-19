"""
app.py
TruthLayer AI - main Streamlit application.

Pipeline: PDF upload -> text extraction -> claim extraction (Gemini) ->
prioritization -> live web search (Tavily) -> verification (Gemini) ->
confidence scoring -> dashboard + downloadable report.
"""

import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from dotenv import load_dotenv
from google import genai
from tavily import TavilyClient

import config
import style
from claim_extractor import extract_claims
from pdf_processor import extract_text_from_pdf
from report_generator import build_json_report, build_pdf_report
from verifier import generate_executive_summary, verify_all_claims

load_dotenv()


# ----------------------------------------------------------------------
# Page setup
# ----------------------------------------------------------------------
st.set_page_config(
    page_title=f"{config.APP_NAME} - Fact Checker",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(style.inject_css(), unsafe_allow_html=True)


# ----------------------------------------------------------------------
# API key resolution: Streamlit secrets (cloud) -> .env (local) -> sidebar input
# ----------------------------------------------------------------------
import pathlib

def _secrets_file_exists() -> bool:
    candidates = [
        pathlib.Path.home() / ".streamlit" / "secrets.toml",
        pathlib.Path(__file__).parent / ".streamlit" / "secrets.toml",
    ]
    return any(p.exists() for p in candidates)


def get_key(name: str) -> str:
    if _secrets_file_exists():
        try:
            if name in st.secrets:
                return st.secrets[name]
        except Exception:
            pass
    return os.getenv(name, "")


if "gemini_key" not in st.session_state:
    st.session_state.gemini_key = get_key("GEMINI_API_KEY")
if "tavily_key" not in st.session_state:
    st.session_state.tavily_key = get_key("TAVILY_API_KEY")
if "results" not in st.session_state:
    st.session_state.results = None
if "executive_summary" not in st.session_state:
    st.session_state.executive_summary = ""
if "source_filename" not in st.session_state:
    st.session_state.source_filename = ""


# ----------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------
with st.sidebar:
    st.markdown(f"### 🛡️ {config.APP_NAME}")
    st.caption(config.APP_TAGLINE)
    st.divider()

    st.markdown("**API Configuration**")
    st.session_state.gemini_key = st.text_input(
        "Gemini API key", value=st.session_state.gemini_key, type="password",
        help="https://aistudio.google.com/apikey",
    )
    st.session_state.tavily_key = st.text_input(
        "Tavily API key", value=st.session_state.tavily_key, type="password",
        help="https://app.tavily.com",
    )

    st.divider()
    st.markdown("**Pipeline settings**")
    max_claims = st.slider(
        "Max claims to verify", min_value=5, max_value=30,
        value=config.MAX_CLAIMS_DEFAULT,
        help="Caps API usage. High-priority claims (stats, revenue, %) are verified first.",
    )

    st.divider()
    st.caption(
        "Need a test document? Generate a sample 'trap' PDF with "
        "`python test_pdfs/generate_trap_pdf.py` and upload it here."
    )


# ----------------------------------------------------------------------
# Hero
# ----------------------------------------------------------------------
st.markdown(style.hero_block(config.APP_NAME, config.APP_TAGLINE), unsafe_allow_html=True)

keys_ready = bool(st.session_state.gemini_key) and bool(st.session_state.tavily_key)
if not keys_ready:
    st.warning("Add your Gemini and Tavily API keys in the sidebar to run a fact check.", icon="🔑")

uploaded_file = st.file_uploader("Upload a PDF to fact-check", type=["pdf"])

run_col, clear_col = st.columns([1, 1])
run_clicked = run_col.button("🔎 Run Fact Check", type="primary", disabled=not (uploaded_file and keys_ready), use_container_width=True)
if clear_col.button("Clear results", use_container_width=True):
    st.session_state.results = None
    st.session_state.executive_summary = ""
    st.rerun()


# ----------------------------------------------------------------------
# Pipeline execution
# ----------------------------------------------------------------------
if run_clicked and uploaded_file is not None:
    try:
        gemini_client = genai.Client(api_key=st.session_state.gemini_key)
        tavily_client = TavilyClient(api_key=st.session_state.tavily_key)

        with st.status("Reading PDF...", expanded=True) as status_box:
            extraction = extract_text_from_pdf(uploaded_file)
            st.write(f"Extracted {extraction.char_count:,} characters across {extraction.total_pages} page(s).")

            status_box.update(label="Extracting factual claims with Gemini...")
            claims = extract_claims(gemini_client, extraction.raw_text, max_claims=max_claims)
            st.write(f"Found {len(claims)} checkable claim(s).")

            if not claims:
                status_box.update(label="No checkable claims found.", state="complete")
                st.session_state.results = []
            else:
                status_box.update(label=f"Verifying {len(claims)} claim(s) against live web evidence...")
                progress_bar = st.progress(0.0)
                progress_text = st.empty()

                def on_progress(done, total, last_result):
                    progress_bar.progress(done / total)
                    progress_text.markdown(
                        f"`{done}/{total}` verified — last: **{last_result.status}** "
                        f"({last_result.claim.text[:70]}{'...' if len(last_result.claim.text) > 70 else ''})"
                    )

                results = verify_all_claims(gemini_client, tavily_client, claims, progress_callback=on_progress)

                status_box.update(label="Writing executive summary...")
                summary = generate_executive_summary(gemini_client, results)

                status_box.update(label="Fact check complete.", state="complete")
                st.session_state.results = results
                st.session_state.executive_summary = summary
                st.session_state.source_filename = uploaded_file.name

    except Exception as e:
        st.error(f"Something went wrong while running the fact check: {e}")


# ----------------------------------------------------------------------
# Results dashboard
# ----------------------------------------------------------------------
results = st.session_state.results

if results is not None and len(results) == 0:
    st.info("No verifiable factual claims were detected in this document.")

elif results:
    verified_ct = sum(1 for r in results if r.status == "Verified")
    inaccurate_ct = sum(1 for r in results if r.status == "Inaccurate")
    false_ct = sum(1 for r in results if r.status == "False")
    accuracy = round(100 * verified_ct / len(results)) if results else 0

    st.markdown("### Summary")
    st.info(st.session_state.executive_summary)

    m1, m2, m3, m4, m5 = st.columns(5)
    m1.markdown(style.metric_card("Total Claims", len(results), "#E7ECF3"), unsafe_allow_html=True)
    m2.markdown(style.metric_card("Verified", verified_ct, style.STATUS_COLORS["Verified"]), unsafe_allow_html=True)
    m3.markdown(style.metric_card("Inaccurate", inaccurate_ct, style.STATUS_COLORS["Inaccurate"]), unsafe_allow_html=True)
    m4.markdown(style.metric_card("False", false_ct, style.STATUS_COLORS["False"]), unsafe_allow_html=True)
    m5.markdown(style.metric_card("Verification Accuracy", f"{accuracy}%", "#6E5BFF"), unsafe_allow_html=True)

    chart_col, _ = st.columns([1, 2])
    with chart_col:
        fig = go.Figure(
            data=[go.Pie(
                labels=["Verified", "Inaccurate", "False"],
                values=[verified_ct, inaccurate_ct, false_ct],
                hole=0.62,
                marker=dict(colors=[
                    style.STATUS_COLORS["Verified"],
                    style.STATUS_COLORS["Inaccurate"],
                    style.STATUS_COLORS["False"],
                ]),
                textinfo="value",
                hoverinfo="label+percent",
            )]
        )
        fig.update_layout(
            showlegend=True,
            margin=dict(l=0, r=0, t=10, b=0),
            height=220,
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color="#8A96A8"),
            legend=dict(orientation="h", yanchor="bottom", y=-0.15),
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

    st.markdown("###  ")

    # Download buttons
    pdf_bytes = build_pdf_report(results, st.session_state.executive_summary, st.session_state.source_filename)
    json_text = build_json_report(results, st.session_state.executive_summary)
    d1, d2 = st.columns(2)
    d1.download_button(
        "⬇ Download PDF report", data=pdf_bytes,
        file_name="truthlayer_report.pdf", mime="application/pdf", use_container_width=True,
    )
    d2.download_button(
        "⬇ Download JSON report", data=json_text,
        file_name="truthlayer_report.json", mime="application/json", use_container_width=True,
    )

    st.divider()

    # Filter + search row
    f1, f2 = st.columns([2, 3])
    status_filter = f1.multiselect(
        "Filter by status", options=["Verified", "Inaccurate", "False"],
        default=["Verified", "Inaccurate", "False"],
    )
    search_term = f2.text_input("Search claims", placeholder="e.g. revenue, 2023, growth...")

    filtered = [
        r for r in results
        if r.status in status_filter
        and (search_term.lower() in r.claim.text.lower() if search_term else True)
    ]

    tab_cards, tab_table = st.tabs(["📋 Claim Cards", "📊 Results Table"])

    with tab_cards:
        if not filtered:
            st.caption("No claims match the current filters.")
        for r in filtered:
            color = style.STATUS_COLORS.get(r.status, "#6E5BFF")
            st.markdown(
                f'<div class="tl-claim-card" style="--tl-card-color:{color};">'
                f'{style.status_badge(r.status)}'
                f'<p class="tl-claim-text" style="margin-top:8px;">{r.claim.text}</p>'
                f'</div>',
                unsafe_allow_html=True,
            )
            with st.expander(f"Details & evidence — {r.claim.type} · {r.claim.priority} priority"):
                st.markdown("**Confidence**")
                st.markdown(style.confidence_bar(r.confidence, r.status), unsafe_allow_html=True)

                st.markdown("**Corrected fact**")
                st.write(r.correct_fact)

                st.markdown("**Reasoning**")
                st.write(r.reason)

                if r.evidence:
                    st.markdown("**Evidence sources**")
                    for e in r.evidence:
                        st.markdown(
                            f'<div class="tl-source-row">{style.credibility_chip(e.credibility)} '
                            f'&nbsp; <a href="{e.url}" target="_blank">{e.title}</a>'
                            f'<br><span style="color:var(--tl-text-muted); font-size:12px;">{e.snippet[:220]}...</span></div>',
                            unsafe_allow_html=True,
                        )
                else:
                    st.caption("No web evidence was found for this claim.")

    with tab_table:
        df = pd.DataFrame([
            {
                "Status": r.status,
                "Confidence": r.confidence,
                "Priority": r.claim.priority,
                "Type": r.claim.type,
                "Claim": r.claim.text,
                "Corrected Fact": r.correct_fact,
                "Sources": len(r.evidence),
            }
            for r in filtered
        ])
        st.dataframe(df, use_container_width=True, hide_index=True)

else:
    st.caption(
        "Upload a PDF and click **Run Fact Check** to extract claims, search live "
        "web evidence, and verify every checkable fact in the document."
    )