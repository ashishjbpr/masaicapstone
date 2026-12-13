# Swiggy Care Copilot

## Overview

This local CPU application estimates refund risk after delivery, routes support tickets and answers questions from a synthetic policy handbook. A deterministic mock produces the replies.

## Setup

From the repository root in PowerShell, use a clean Python 3.12 environment.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## How to reproduce

Run in order. The first embedding run needs internet access unless all-MiniLM-L6-v2 is cached. Set HF_HUB_OFFLINE=1 for subsequent offline runs. The prompt file is generated locally and ignored by Git.

```powershell
python src/generate_data.py
python -m src.data
python -m src.features
python -m src.segments
python -m src.train
python -m src.text
python -m src.llm
python -m src.rag
python -m src.agent
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

With the server running, run `python -m src.api_log` in a second activated terminal. Timings and the registry date depend on the run.

## Repository layout

Generated inputs live in data/raw. All derived tables and the policy index live in data/processed. Reusable modules live in src, local prompt text in prompts, trained artifacts and the registry in models, and evaluation records in docs. The notebooks directory is reserved for exploration. app.py serves the API.

## Versions used

Python 3.12.10 on Windows with CPU inference. See requirements.txt for exact package versions.
