# AutoGuard AI — Improved browser-ready prototype

## What changed
- The Random Forest and Isolation Forest now train from a real CSV file in `data/`, not an invisible dataset generated only in memory.
- Included 10,000 deterministic synthetic rows: 2,000 each for Normal, Overheating, Low oil pressure, Engine misfire, and Cooling system fault.
- Dataset is validated at startup for required columns, missing values, duplicate rows, unknown labels and non-finite numbers.
- `python run.py` starts the local API and opens the dashboard in your default browser. The terminal also prints a URL you can Ctrl+click.
- `start_autoguard.bat` is a simple Windows launcher.

## Dataset explanation
`data/autoguard_synthetic_dataset.csv` contains six numeric input features plus `fault_label`. Every row represents one hypothetical sensor snapshot. The label is the known simulated condition used to train the supervised Random Forest. The Isolation Forest is fitted to the training sensor values to identify unusual patterns. A stratified 80/20 split is used for a demonstration holdout score.

This dataset is synthetic, not fault-free in the sense of all rows being healthy: it is **data-quality checked** and intentionally contains simulated fault examples. It is not measured vehicle telemetry and should not be used for real vehicle safety decisions.

## Hugging Face reference dataset
We reviewed `premswan/engine-predictive-maintenance-data` on Hugging Face (MIT licence; 19,535 rows reported on its dataset card). It contains Engine RPM, lubrication-oil pressure, fuel pressure, coolant pressure, lubrication-oil temperature, coolant temperature, and a binary Engine Condition label (0/1). It is useful as an external binary maintenance benchmark, but it does not contain the same six features or the five detailed fault labels used by this dashboard. Therefore it has **not** been relabelled or falsely merged into the five-class training file. The current environment could not download the HF CSV, so the included training dataset is explicitly synthetic.

Dataset page: https://huggingface.co/datasets/premswan/engine-predictive-maintenance-data

## Run on Windows / VS Code
1. Extract this ZIP.
2. Open the extracted `AutoGuard_AI_Improved` folder in VS Code.
3. Open Terminal → New Terminal.
4. Check Python: `py --version` (Python 3.11 recommended).
5. Create environment: `py -3.11 -m venv .venv`
6. Activate: `.venv\Scripts\Activate.ps1`
   If blocked: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` then activate again.
7. Install: `python -m pip install -r requirements.txt`
8. Run: `python run.py`

The browser should open automatically. If not, Ctrl+click `http://127.0.0.1:8000` in the VS Code terminal. Keep the terminal open while using the site. Stop with Ctrl+C. Alternatively double-click `start_autoguard.bat` after dependencies are installed.

## Inputs
- Manual: enter six readings and press Run AI diagnostic.
- Scenarios: choose one of the five built-in scenarios.
- CSV upload: upload a CSV with columns `engine_temperature,oil_pressure,rpm,vibration,coolant_temperature,battery_voltage`; the last row is analysed.

Example CSV header:
```csv
engine_temperature,oil_pressure,rpm,vibration,coolant_temperature,battery_voltage
92,42,1800,1.1,88,13.8
121,13,1250,4.4,115,13.6
```

## Limitations
- The dashboard receives manually entered or uploaded data; it is not connected to a physical car or OBD-II adapter.
- The model score is a holdout score on synthetic data, not real-world accuracy.
- The risk score is a hand-designed illustrative indicator, not a calibrated failure probability or remaining-useful-life estimate.
- The engine graphic is conceptual and not to scale.
- Do not use this educational prototype to make vehicle safety decisions; consult a qualified mechanic.


## ChatGPT-style AI chat
AutoGuard includes a separate conversational chat interface backed by the OpenAI API. Unlike the diagnostic agents, the chat can answer open-ended questions and maintain recent conversation context. It can also receive the latest diagnostic report as context when one has been generated.

### Configure the AI chat
1. Create an OpenAI API key in your OpenAI developer account. API usage is billed separately from a ChatGPT subscription.
2. Copy `.env.example` and rename the copy to `.env` in the main `AutoGuard_AI_Improved` project folder (the same folder as `run.py`).
3. Open `.env` and replace `put_your_openai_api_key_here` with your API key. Keep the key private; do not paste it into frontend files or share it.
4. Save `.env`, stop the server with Ctrl+C, then restart with `python run.py`.
5. Open the **AI Chat** section in the dashboard and ask questions.

The default model is `gpt-4o-mini`. You can change `OPENAI_MODEL` in `.env` to another model available to your API account. If the API key is missing, the chat will show a setup message. A ChatGPT subscription does not automatically include API credits.

### Chat and safety notes
- The browser sends recent user/assistant chat messages to the backend. The API key stays in the backend `.env` file.
- The chat uses the latest diagnostic as context when available, but the model may make mistakes. AutoGuard is an educational prototype trained on synthetic data, not a certified vehicle diagnostic product.
