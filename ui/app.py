import asyncio
import sys
from pathlib import Path

import streamlit as st
from google.adk.runners import InMemoryRunner
from google.genai import types


# PROJECT IMPORTS

PROJECT_ROOT = Path(__file__).resolve().parent.parent

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from agents.pipeline import root_agent
from validation.static_analysis import build_baseline


# APP CONFIG
APP_NAME = "agents"
USER_ID = "web_ui_user"


st.set_page_config(
    page_title="Agentic Software Debugger",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# CUSTOM STYLE

st.markdown(
    """
    <style>


    .stApp {
        background:
            radial-gradient(
                circle at 85% 5%,
                rgba(61, 214, 208, 0.06),
                transparent 30%
            ),
            #0A1220;
    }

    .block-container {
        max-width: 1450px;
        padding-top: 2.7rem;
        padding-bottom: 5rem;
    }


# CUSTOM STYLE

    .project-kicker {
        color: #3DD6D0;
        font-size: 0.92rem;
        font-weight: 800;
        letter-spacing: 0.08em;
        margin-bottom: 1.1rem;
    }

    .main-title {
        color: #F4F7FB;
        font-size: 3.65rem;
        line-height: 1.06;
        font-weight: 800;
        letter-spacing: -0.035em;
        margin: 0;
    }

    .accent-line {
        width: 100%;
        height: 2px;
        margin-top: 1.5rem;
        margin-bottom: 2rem;
        background: linear-gradient(
            90deg,
            #3DD6D0,
            #31445E 55%,
            transparent
        );
    }

    .subtitle {
        color: #D4DDEA;
        font-size: 1.35rem;
        line-height: 1.65;
        max-width: 900px;
        margin-bottom: 1.3rem;
    }


    #PIPELINE LABEL

    .pipeline-strip {
        display: flex;
        align-items: center;
        gap: 0.7rem;
        flex-wrap: wrap;
        margin-bottom: 4rem;
    }

    .pipeline-chip {
        border: 1px solid #2C435D;
        background: rgba(17, 28, 46, 0.8);
        color: #AFC2D8;
        padding: 0.42rem 0.8rem;
        border-radius: 6px;
        font-size: 0.72rem;
        font-weight: 800;
        letter-spacing: 0.08em;
    }

    .pipeline-arrow {
        color: #3DD6D0;
        font-weight: 700;
    }


       # SECTION LABELS

    .section-label {
        color: #3DD6D0;
        font-size: 0.78rem;
        letter-spacing: 0.1em;
        font-weight: 800;
        margin-top: 1rem;
        margin-bottom: 0.5rem;
    }

    .section-title {
        color: #F4F7FB;
        font-size: 1.65rem;
        font-weight: 750;
        margin-bottom: 1rem;
    }


       # TEXT AREA
    div[data-testid="stTextArea"] textarea {
        background-color: #0D1727 !important;
        color: #E7EDF5 !important;
        border: 1px solid #304761 !important;
        border-radius: 8px !important;
        font-family:
            "SFMono-Regular",
            Consolas,
            "Liberation Mono",
            Menlo,
            monospace !important;
        font-size: 0.92rem !important;
        line-height: 1.55 !important;
    }

    div[data-testid="stTextArea"] textarea:focus {
        border-color: #3DD6D0 !important;
        box-shadow: 0 0 0 1px #3DD6D0 !important;
    }


       #FILE UPLOADER

    div[data-testid="stFileUploaderDropzone"] {
        background-color: #0D1727;
        border: 1px dashed #3A5874;
        border-radius: 8px;
    }


       # BUTTONS

    div[data-testid="stButton"] > button[kind="primary"] {
        background: linear-gradient(
            100deg,
            #24BBB8,
            #3DD6D0
        );
        color: #071018;
        border: none;
        border-radius: 6px;
        font-weight: 900;
        letter-spacing: 0.06em;
        min-height: 3.2rem;
        box-shadow: 0 0 22px rgba(61, 214, 208, 0.16);
    }

    div[data-testid="stButton"] > button[kind="primary"]:hover {
        box-shadow: 0 0 28px rgba(61, 214, 208, 0.32);
        transform: translateY(-1px);
    }


   # STATUS / METRIC CARDS

    .metric-card {
        background: #101B2D;
        border: 1px solid #263B54;
        border-radius: 8px;
        padding: 1rem 1.1rem;
        min-height: 105px;
    }

    .metric-number {
        color: #F4F7FB;
        font-size: 2rem;
        line-height: 1;
        font-weight: 800;
        margin-bottom: 0.55rem;
    }

    .metric-label {
        color: #91A6BE;
        font-size: 0.72rem;
        font-weight: 800;
        letter-spacing: 0.1em;
    }

    .status-fixed {
        color: #3DD6D0;
        font-weight: 900;
    }

    .status-clean {
        color: #72C7FF;
        font-weight: 900;
    }

    .status-unresolved {
        color: #FF6B7C;
        font-weight: 900;
    }



      # ISSUE BADGES

    .badge {
        display: inline-block;
        padding: 0.22rem 0.55rem;
        border-radius: 4px;
        font-size: 0.68rem;
        font-weight: 900;
        letter-spacing: 0.07em;
        margin-right: 0.4rem;
    }

    .critical {
        color: #FF8997;
        background: rgba(255, 76, 100, 0.12);
        border: 1px solid rgba(255, 76, 100, 0.3);
    }

    .major {
        color: #FFBF69;
        background: rgba(255, 176, 76, 0.10);
        border: 1px solid rgba(255, 176, 76, 0.28);
    }

    .minor {
        color: #72C7FF;
        background: rgba(75, 165, 255, 0.10);
        border: 1px solid rgba(75, 165, 255, 0.25);
    }

    .style {
        color: #A9B8CA;
        background: rgba(169, 184, 202, 0.08);
        border: 1px solid rgba(169, 184, 202, 0.18);
    }


       # DIVIDER

    hr {
        border-color: #24374E !important;
    }


       # HIDE STREAMLIT DECORATION

    #MainMenu {
        visibility: hidden;
    }

    footer {
        visibility: hidden;
    }

    </style>
    """,
    unsafe_allow_html=True,
)


# SESSION STATE

if "code_input" not in st.session_state:
    st.session_state.code_input = ""

if "uploaded_signature" not in st.session_state:
    st.session_state.uploaded_signature = None

if "result_state" not in st.session_state:
    st.session_state.result_state = None

if "last_source_code" not in st.session_state:
    st.session_state.last_source_code = ""


# HELPERS

DEMO_CODE = """def calculate_total(items):
    total = 0

    for i in range(len(items) + 1):
        total += items[i]

    return total
"""


def load_demo_code():
    st.session_state.code_input = DEMO_CODE
    st.session_state.result_state = None


def clear_editor():
    st.session_state.code_input = ""
    st.session_state.result_state = None


def editor_changed():
    st.session_state.result_state = None


def severity_counts(issues):
    counts = {
        "CRITICAL": 0,
        "MAJOR": 0,
        "MINOR": 0,
        "STYLE": 0,
    }

    for issue in issues:
        severity = issue.get("severity")

        if severity in counts:
            counts[severity] += 1

    return counts


async def run_debugger(source_code: str) -> dict:
    """
    Run the complete ASW pipeline:
        baseline
        -> Analyst
        -> conditional Fixer/Validator loop
    """

    baseline = build_baseline(source_code)

    runner = InMemoryRunner(
        agent=root_agent,
        app_name=APP_NAME,
    )

    session = await runner.session_service.create_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        state={
            "original_code": source_code,
            "baseline": baseline,
        },
    )

    message = types.Content(
        role="user",
        parts=[
            types.Part(
                text=(
                    "Analyze the Python code from session state "
                    "and repair it if necessary."
                )
            )
        ],
    )

    async for _ in runner.run_async(
        user_id=USER_ID,
        session_id=session.id,
        new_message=message,
    ):
        pass

    updated_session = await runner.session_service.get_session(
        app_name=APP_NAME,
        user_id=USER_ID,
        session_id=session.id,
    )

    return dict(updated_session.state)


def render_issue(issue: dict):
    severity = issue.get("severity", "UNKNOWN")
    css_class = severity.lower()

    issue_id = issue.get("id", "ISSUE")
    category = issue.get("category", "other")
    line = issue.get("line")
    source = issue.get("source", "unknown")
    rule = issue.get("rule")

    st.markdown(
        f"""
        <span class="badge {css_class}">
            {severity}
        </span>
        <strong>{issue_id}</strong>
        """,
        unsafe_allow_html=True,
    )

    location = f"Line {line}" if line is not None else "Line unknown"

    detail = f"{location} · {category} · {source}"

    if rule:
        detail += f" · {rule}"

    st.caption(detail)

    st.write(issue.get("message", ""))


# HEADER

st.markdown(
    """
    <div class="project-kicker">
        SP-202 RED / PROTOTYPE INTERFACE
    </div>

    <div class="main-title">
        Agentic Software<br>
        Debugger &amp; Documenter
    </div>

    <div class="accent-line"></div>

    <div class="subtitle">
        From Python bugs to analysis, proposed fixes,
        validation, and documentation.
    </div>

    <div class="pipeline-strip">
        <span class="pipeline-chip">STATIC ANALYSIS</span>
        <span class="pipeline-arrow">→</span>
        <span class="pipeline-chip">ANALYST</span>
        <span class="pipeline-arrow">→</span>
        <span class="pipeline-chip">FIXER</span>
        <span class="pipeline-arrow">→</span>
        <span class="pipeline-chip">VALIDATOR</span>
    </div>
    """,
    unsafe_allow_html=True,
)


# INPUT SECTION

st.markdown(
    """
    <div class="section-title">Submit Python source code</div>
    """,
    unsafe_allow_html=True,
)

uploaded_file = st.file_uploader(
    "Drop a Python file here or click Browse",
    type=["py"],
    max_upload_size=2,
    help="Upload one Python .py source file.",
)

if uploaded_file is not None:
    signature = (
        uploaded_file.name,
        uploaded_file.size,
    )

    if st.session_state.uploaded_signature != signature:
        try:
            uploaded_text = uploaded_file.getvalue().decode("utf-8")

            st.session_state.code_input = uploaded_text
            st.session_state.uploaded_signature = signature
            st.session_state.result_state = None

        except UnicodeDecodeError:
            st.error("The uploaded file could not be read as UTF-8 text.")


button_left, button_right, spacer = st.columns([1.2, 1, 5])

with button_left:
    st.button(
        "LOAD DEMO CODE",
        on_click=load_demo_code,
        width="stretch",
    )

with button_right:
    st.button(
        "CLEAR",
        on_click=clear_editor,
        width="stretch",
    )


source_code = st.text_area(
    "Python source code",
    key="code_input",
    height=420,
    placeholder=("Paste Python code here...\n\ndef example(value):\n    return value"),
    on_change=editor_changed,
)


# RUN

run_left, run_center, run_right = st.columns([3, 2, 3])

with run_center:
    run_clicked = st.button(
        "⚡  RUN DEBUGGER",
        type="primary",
        width="stretch",
    )


if run_clicked:
    if not source_code.strip():
        st.warning(
            "Paste Python code or upload a .py file before running the debugger."
        )

    else:
        with st.spinner("Running Analyst → Fixer → Validator..."):
            try:
                result = asyncio.run(run_debugger(source_code))

                st.session_state.result_state = result
                st.session_state.last_source_code = source_code

            except Exception as error:
                error_message = str(error)

                if (
                    "503" in error_message
                    or "UNAVAILABLE" in error_message
                    or "high demand" in error_message.lower()
                ):
                    st.error(
                        "The Gemini model is temporarily unavailable due "
                        "to high traffic. Your code was not lost. "
                        "Please try RUN DEBUGGER again."
                    )

                else:
                    st.error("The debugger could not complete the pipeline.")

                    with st.expander("Show technical error"):
                        st.exception(error)


# RESULTS

state = st.session_state.result_state


if state is not None:
    st.markdown("---")

    st.markdown(
        """
        <div class="section-title">Debugger output</div>
        """,
        unsafe_allow_html=True,
    )

    issues = state.get(
        "analysis_issues",
        [],
    )

    status = state.get(
        "status",
        "UNKNOWN",
    )

    attempts = state.get(
        "attempt_history",
        [],
    )

    final_code = state.get(
        "final_code",
        st.session_state.last_source_code,
    )

    counts = severity_counts(issues)

    # SUMMARY CARDS

    status_col, critical_col, major_col, attempts_col = st.columns(4)

    if status == "FIXED":
        status_class = "status-fixed"
        display_status = "FIXED"

    elif status == "NO_ISSUES_FOUND":
        status_class = "status-clean"
        display_status = "CLEAN"

    else:
        status_class = "status-unresolved"
        display_status = status

    with status_col:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-number {status_class}">
                    {display_status}
                </div>
                <div class="metric-label">PIPELINE STATUS</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with critical_col:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-number">
                    {counts["CRITICAL"]}
                </div>
                <div class="metric-label">CRITICAL</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with major_col:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-number">
                    {counts["MAJOR"]}
                </div>
                <div class="metric-label">MAJOR</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with attempts_col:
        st.markdown(
            f"""
            <div class="metric-card">
                <div class="metric-number">
                    {len(attempts)}
                </div>
                <div class="metric-label">REPAIR ATTEMPTS</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    st.write("")

    # RESULT TABS

    analysis_tab, original_tab, fixed_tab, history_tab = st.tabs(
        [
            "Analysis Issues",
            "Original Code",
            "Fixed Code",
            "Attempt History",
        ]
    )

    # ANALYSIS

    with analysis_tab:
        if not issues:
            st.success("No issues were reported.")

        else:
            serious = [
                issue
                for issue in issues
                if issue.get("severity") in {"CRITICAL", "MAJOR"}
            ]

            additional = [
                issue for issue in issues if issue.get("severity") in {"MINOR", "STYLE"}
            ]

            if serious:
                st.markdown("### Important Issues")

                for issue in serious:
                    with st.container(border=True):
                        render_issue(issue)

            if additional:
                st.markdown("### Additional Findings")

                for issue in additional:
                    with st.container(border=True):
                        render_issue(issue)

    # ORIGINAL

    with original_tab:
        st.code(
            st.session_state.last_source_code,
            language="python",
            line_numbers=True,
        )

    # FIXED

    with fixed_tab:
        st.code(
            final_code,
            language="python",
            line_numbers=True,
        )

        st.download_button(
            "DOWNLOAD FINAL PYTHON FILE",
            data=final_code,
            file_name="fixed_code.py",
            mime="text/x-python",
            width="stretch",
        )

    # ATTEMPT HISTORY

    with history_tab:
        if not attempts:
            st.info("The repair loop was not needed.")

        else:
            for attempt in attempts:
                attempt_number = attempt.get(
                    "attempt",
                    "?",
                )

                passed = attempt.get(
                    "passed",
                    False,
                )

                label = f"Attempt {attempt_number} — {'PASSED' if passed else 'FAILED'}"

                with st.expander(label):
                    candidate = attempt.get(
                        "candidate_code",
                        "",
                    )

                    findings = attempt.get(
                        "findings",
                        [],
                    )

                    st.code(
                        candidate,
                        language="python",
                        line_numbers=True,
                    )

                    if findings:
                        st.markdown("**Validator findings:**")

                        for finding in findings:
                            st.write(f"- {finding.get('message', '')}")

                    else:
                        st.success("Validator found no blocking issues.")


# FOOTER

st.markdown("---")

st.caption("SP-202 RED  ·  CS 4850")
