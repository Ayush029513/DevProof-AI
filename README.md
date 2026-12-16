# DevProof AI

An AI-powered local Python code review and repair agent that detects bugs, analyzes code quality, proposes fixes, validates changes, and runs regression tests before allowing modifications.

## Overview

DevProof AI is designed to assist developers in identifying and fixing issues in Python repositories.

It combines local AI models, static analysis, logical bug detection, test analysis, and regression testing to create a controlled code review and repair workflow.

The system uses locally running AI models through Ollama, allowing developers to perform code analysis without depending on paid cloud AI APIs.

## Key Features

- Automated Python repository scanning
- AI-powered code review using Ollama
- AI finding verification
- Static code analysis using Ruff
- Logical bug detection
- Related test context extraction
- Automated fix proposal generation
- Fix validation and syntax checking
- Targeted regression testing
- Full regression testing
- Human approval before applying changes
- Safe file modification with original-file snapshot verification
- Automated test suite for core components

## Architecture

DevProof AI follows a multi-stage code review and repair workflow.

1. Repository Scanner
2. Baseline Regression Testing
3. AI Code Reviewer
4. Finding Verifier
5. Static Analyzer
6. Bug Hunter
7. Logical Bug Detector
8. Test Context Analyzer
9. Developer Agent
10. Fix Validator
11. Targeted Regression Tester
12. Full Regression Tester
13. Human Approval Agent
14. Safe File Applier

Each component performs a specific task to help ensure that proposed code changes are checked before they are applied.

### Architecture Diagram

![DevProof AI Architecture](assets/architecture.png)

## Technologies Used

- Python 3.12
- Ollama
- Qwen 2.5 Coder
- LangChain
- Pytest
- Ruff
- AST-based code analysis

## Project Structure

```text
DevProof-AI/
│
├── agents/
│   ├── approval_agent.py
│   ├── bug_hunter.py
│   ├── code_reviewer.py
│   ├── developer_agent.py
│   ├── finding_verifier.py
│   ├── fix_validator.py
│   ├── logical_bug_detector.py
│   ├── patch_applier.py
│   ├── regression_tester.py
│   ├── review_pipeline.py
│   ├── safe_file_applier.py
│   └── static_analyzer.py
│
├── config/
│   └── llm.py
│
├── core/
│   ├── repository_scanner.py
│   └── test_context_analyzer.py
│
├── results/
│   └── code_review_report.md
│
├── tests/
│
├── assets/
│   └── test-results.png
│
├── .gitignore
├── README.md
├── pyproject.toml
└── requirements.txt
```

*The structure above highlights the main project components. Your actual folders may contain additional files.*

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/Ayush029513/DevProof-AI.git
cd DevProof-AI
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Install Ollama

Install Ollama and download the local coding model:

```bash
ollama pull qwen2.5-coder:3b
```

Make sure Ollama is running before executing DevProof AI.

## Usage

Run the review pipeline against a Python repository:

```bash
python -c "from agents.review_pipeline import DevProofReviewPipeline; DevProofReviewPipeline().run('../DevProof-Test-Repository')"
```

Replace the repository path with the path of the Python project you want to review.

## Run Tests

Execute the complete test suite:

```bash
python -m pytest -v
```

Check code quality using Ruff:

```bash
ruff check .
```

## Test Results

DevProof AI currently has **56 automated tests, all passing**.

Latest test execution:

- Total tests: 56
- Passed: 56
- Failed: 0
- Execution time: 10.41 seconds

![DevProof AI Test Results](assets/test-results.png)

## Safety Mechanism

DevProof AI follows a controlled repair workflow.

- Original source files are preserved during fix validation.
- Proposed changes are checked before application.
- Targeted and full regression tests are used to verify changes.
- Human approval is required before applying a proposed fix.
- Original file snapshots are checked before safe application.
- Unsafe or unvalidated modifications are rejected.

The system is designed to prevent unvalidated changes from being applied automatically.

## Project Goal

The goal of DevProof AI is to build a reliable local AI development assistant that can review Python code, identify potential bugs, suggest corrections, and verify proposed fixes before modifying source files.

## Future Improvements

- Support for additional programming languages
- Improved AI fix accuracy
- More advanced bug detection
- Better reporting and visualization
- Developer-friendly interface
- Git integration

## Author

**Ayush Gharpinde**

GitHub: https://github.com/Ayush029513