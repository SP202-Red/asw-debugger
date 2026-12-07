# Agentic Software Debugger & Documenter

**SP-202 Red | CS 4850, Section 01 | Fall 2026**  
Kennesaw State University · Project advisor: Sharon Perry

## Project overview

The Agentic Software Debugger & Documenter (ASW Debugger) is a Python application that analyzes source code, proposes repairs for serious issues, validates repair candidates, and generates documentation. It combines deterministic static analysis with AI-assisted semantic analysis using Google Gemini and Google Agent Development Kit (ADK).

Users can paste Python source code or upload a `.py` file through a Streamlit web interface, review findings and repair attempts, and download the resulting code, README documentation, and change summary.

## Team

| Name | Role |
| --- | --- |
| David Lawal | Team Lead / Documentation |
| Aiya Bakhitzhanova | Developer |
| Douglas Tanyanyiwa | Developer |
| Kevin Ramirez | Documentation |
| Jordan Jones | Documentation |

## Architecture

```mermaid
flowchart TD
    A[Streamlit input: paste or upload Python] --> B[Baseline: syntax, Ruff, Pylint]
    B --> C[Analyst Agent]
    C --> D{Critical or major findings?}
    D -- No --> E[NO_ISSUES_FOUND: preserve original code]
    D -- Yes --> F[Fixer Agent]
    F --> G[Validator]
    G -- Retry if needed and attempts remain --> F
    G -- Pass or attempt limit --> H[FIXED or UNRESOLVED]
    E --> I[Documenter Agent]
    H --> I
    I --> J[Documentation postprocessing and AST check]
    J --> K[Streamlit results and downloads]
```

The custom `ASWPipelineAgent` coordinates the agents through shared ADK session state. The repair loop runs only if the Analyst reports a CRITICAL or MAJOR finding, with a maximum of three repair attempts. The Documenter follows the repair decision and produces documentation for fixed or unchanged code, or a status summary for unresolved repairs.

## Technology stack

| Technology | Purpose |
| --- | --- |
| Python 3.13 | Application and agent implementation |
| Google ADK | Agent orchestration and shared session state |
| Google Gemini / Google Gen AI SDK | AI-assisted analysis, repair and documentation |
| Pydantic | Structured agent output |
| Python AST, Ruff, Pylint | Deterministic source analysis and validation |
| pytest | Automated component and repair-loop testing |
| Streamlit | Interactive debugger interface |
| HTML, CSS, JavaScript / GitHub Pages | Public project homepage and academic deliverables |
| Git, GitHub | Version control and collaboration |

## Installation

Python 3.13 is recommended because it was used for the team's local testing. Access to this repository and a valid Gemini API key are required.

```bash
git clone https://github.com/SP202-Red/asw-debugger.git
cd asw-debugger
python3.13 -m venv .venv
```

Activate the virtual environment:

- macOS/Linux: `source .venv/bin/activate`
- Windows PowerShell: `.venv\Scripts\Activate.ps1`

Install dependencies:

```bash
python -m pip install -r requirements.txt
```

Create a `.env` file in the project root using `.env.example` as a template. The following model was used in the successful integration testing workflow; use the team's currently working model or another compatible Gemini model available to your API key.

```dotenv
GOOGLE_GENAI_USE_ENTERPRISE=FALSE
GOOGLE_API_KEY=YOUR_OWN_API_KEY
GEMINI_MODEL=gemini-3.5-flash-lite
```

Obtain a key through [Google AI Studio](https://aistudio.google.com/apikey). Never commit `.env`, API keys, or `.streamlit/secrets.toml` to GitHub.

## Run the application

From the project root, with the virtual environment activated:

```bash
python -m streamlit run ui/app.py
```

Open <http://localhost:8501>. Paste source code or upload a Python file, then select **RUN DEBUGGER**. Review the analysis issues, original code, repair output, attempt history, and documentation tabs.

## Testing

Run the automated component tests:

```bash
python -m pytest tests/ -q
```

Run the live integration cases (requires a configured Gemini API key and network access):

```bash
python pipeline_state_test.py clean
python pipeline_state_test.py bug
python pipeline_state_test.py syntax
python pipeline_state_test.py logic
```

During development, the integrated application passed 79 automated component tests and four live integration scenarios: clean code, an undefined variable, a syntax error, and a loop-bound logic error. Live AI outputs may vary; these are recorded development results, not a guarantee of future results.

## Project structure

```text
asw-debugger/
├── agents/
│   ├── analyst/
│   ├── fixer/
│   ├── validator/
│   ├── documenter/
│   ├── pipeline.py
│   └── repair_loop.py
├── validation/
├── tests/
├── scripts/
├── ui/
│   └── app.py
├── docs/
│   ├── index.html
│   ├── site-config.json
│   ├── assets/team/
│   └── reports/
├── .streamlit/
│   └── config.toml
├── .env.example
├── config.yaml
├── pipeline_state_test.py
├── pytest.ini
└── requirements.txt
```

## Project website and deployment

The `docs/` directory contains the static project homepage, team photographs, and links to the final academic deliverables. Preview it locally using:

```bash
python -m http.server 8000 --bind 127.0.0.1 --directory docs
```

Open <http://localhost:8000>. The static homepage can be published through GitHub Pages. GitHub Pages does not execute the Python backend; the live Streamlit debugger must run locally or be hosted on a Python-compatible service such as Streamlit Community Cloud.

The project homepage configuration is stored in `docs/site-config.json`. Add the approved PDF deliverables to `docs/reports/` and configure the actual public homepage, presentation video, and deployed debugger URLs after they are available.

Repository: <https://github.com/SP202-Red/asw-debugger>

## Limitations and responsible use

- The application is intended for individual Python source files, rather than complete multi-file applications.
- AI-generated findings and repairs may be incomplete or incorrect; review the proposed changes before using them.
- A FIXED result indicates that the available static repair validation passed, not that functional correctness has been proven. NO_ISSUES_FOUND means no CRITICAL or MAJOR findings were reported.
- The documentation AST check helps prevent executable structure changes during documentation. It does not prove that all generated documentation is factually accurate or that all runtime behavior is identical.
- Gemini requires network access and is subject to API availability, quotas, and usage costs.
- Submitted source code is sent to the Gemini API. Do not upload credentials, confidential source code, or personal information.

