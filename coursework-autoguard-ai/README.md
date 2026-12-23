# AutoGuard AI

Vehicle fault diagnosis and predictive maintenance prototype using five specialized agents and an agent coordinator. The backend uses Random Forest and Isolation Forest with a synthetic dataset of 10,000 rows. The dashboard supports manual readings, scenarios and CSV uploads.

## Run locally

Python 3.11 recommended. From this folder:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python run.py
```

Open http://127.0.0.1:8000 if the browser does not open. Optional AI chat uses Groq: copy `.env.example` to `.env` and enter your own key. Never commit `.env`.

## Agents

- Sensor monitoring
- Anomaly detection
- Fault diagnosis
- Predictive risk
- Maintenance advisor

The coordinator connects the agents. This is an educational prototype, not a real vehicle safety system.

[Coursework report](coursework-report.pdf) | [Original project notes](README-original.md) (older chat setup instructions may be outdated).
