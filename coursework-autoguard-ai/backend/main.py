
from pathlib import Path
import os
import json
import urllib.request
import urllib.error
import random
import math
import pandas as pd

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .models import ModelBundle, FEATURES
from .agents import AgentCoordinator


ROOT = Path(__file__).resolve().parent.parent
app = FastAPI(title="AutoGuard AI API", version="1.0")

models = ModelBundle()
training_accuracy = models.train()
coordinator = AgentCoordinator(models)

app.mount("/static", StaticFiles(directory=ROOT / "frontend"), name="static")


def load_local_env():
    # Lightweight .env reader; keeps API keys on the backend.
    env_file = ROOT / ".env"
    if env_file.exists():
        for raw_line in env_file.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and value and key not in os.environ:
                os.environ[key] = value


load_local_env()


@app.exception_handler(RequestValidationError)
async def friendly_validation_errors(request, exc):
    messages = {
        "engine_temperature": "Engine temperature must be between -50 and 250 °C.",
        "oil_pressure": "Oil pressure must be between 0 and 200 PSI.",
        "rpm": "Engine speed must be between 0 and 15,000 RPM.",
        "vibration": "Vibration must be between 0 and 30.",
        "coolant_temperature": "Coolant temperature must be between -50 and 250 °C.",
        "battery_voltage": "Battery voltage must be between 0 and 30 V.",
    }

    errors = []
    for item in exc.errors():
        location = item.get("loc", [])
        field = location[-1] if location else ""

        if field in messages:
            errors.append(messages[field])
        elif item.get("type") == "missing":
            errors.append(
                f"Please provide a value for {str(field).replace('_', ' ')}."
            )
        else:
            errors.append(
                f"Please enter a valid number for {str(field).replace('_', ' ')}."
            )

    return JSONResponse(
        status_code=422,
        content={
            "detail": " ".join(errors) or "Please check your input values."
        },
    )


class ChatMessage(BaseModel):
    role: str
    content: str = Field(min_length=1, max_length=8000)


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_length=1, max_length=30)
    diagnostic: dict | None = None


class SensorInput(BaseModel):
    engine_temperature: float = Field(ge=-50, le=250)
    oil_pressure: float = Field(ge=0, le=200)
    rpm: float = Field(ge=0, le=15000)
    vibration: float = Field(ge=0, le=30)
    coolant_temperature: float = Field(ge=-50, le=250)
    battery_voltage: float = Field(ge=0, le=30)


@app.get("/")
def home():
    return FileResponse(ROOT / "frontend" / "index.html")


@app.get("/api/health")
def health():
    return {
        "status": "online",
        "demo_model_accuracy": round(training_accuracy * 100, 1),
        "dataset_rows": models.dataset_rows,
        "dataset_type": "synthetic educational data",
    }


@app.get("/api/chat/status")
def chat_status():
    return {
        "configured": bool(os.getenv("GROQ_API_KEY")),
        "provider": "Groq",
        "model": os.getenv("GROQ_MODEL", "openai/gpt-oss-120b"),
        "agent_orchestration": True,
        "agents": [
            "Sensor Monitoring Agent",
            "Anomaly Detection Agent",
            "Fault Diagnosis Agent",
            "Predictive Risk Agent",
            "Maintenance Advisor Agent",
        ],
    }


CHAT_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_latest_diagnostic",
            "description": (
                "Retrieve and explain the most recent AutoGuard diagnostic "
                "already run in the dashboard. Use this when the user asks "
                "about their latest report, sensor readings, fault, risk, "
                "or recommendations."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "run_full_diagnostic",
            "description": (
                "Run the complete AutoGuard diagnostic pipeline on six sensor "
                "readings. This invokes all five specialist agents: Sensor "
                "Monitoring, Anomaly Detection, Fault Diagnosis, Predictive "
                "Risk, and Maintenance Advisor. Use only when the user supplies "
                "sensor values or explicitly asks to analyse a supplied set "
                "of readings. Never invent missing readings."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "engine_temperature": {
                        "type": "number",
                        "description": "Engine temperature in Celsius",
                    },
                    "oil_pressure": {
                        "type": "number",
                        "description": "Oil pressure in PSI",
                    },
                    "rpm": {
                        "type": "number",
                        "description": "Engine speed in RPM",
                    },
                    "vibration": {
                        "type": "number",
                        "description": "Vibration reading",
                    },
                    "coolant_temperature": {
                        "type": "number",
                        "description": "Coolant temperature in Celsius",
                    },
                    "battery_voltage": {
                        "type": "number",
                        "description": "Battery voltage",
                    },
                },
                "required": [
                    "engine_temperature",
                    "oil_pressure",
                    "rpm",
                    "vibration",
                    "coolant_temperature",
                    "battery_voltage",
                ],
                "additionalProperties": False,
            },
        },
    },
]


def _diagnostic_for_chat(diagnostic):
    if not diagnostic:
        return None

    allowed = (
        "sensors",
        "overall_status",
        "sensor_agent",
        "anomaly_agent",
        "diagnosis_agent",
        "risk_agent",
        "maintenance_agent",
        "agents",
        "model_note",
    )
    return {key: diagnostic[key] for key in allowed if key in diagnostic}


def _call_groq(payload, api_key):
    """Send one chat-completions request to Groq."""

    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "User-Agent": "AutoGuard-AI/1.0",
            "Accept": "application/json",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            return json.loads(response.read().decode("utf-8"))

    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")

        # Preserve the response for the outer exception handler.
        exc.groq_error_body = error_body

        print("\n========== GROQ API ERROR ==========")
        print("HTTP STATUS:", exc.code)
        print("RESPONSE BODY:", error_body)
        print("====================================\n")

        raise


def _execute_chat_tool(name, arguments, latest_diagnostic):
    if name == "get_latest_diagnostic":
        if not latest_diagnostic:
            return {
                "available": False,
                "message": (
                    "No diagnostic has been run in this dashboard session yet. "
                    "Ask the user to run a diagnostic or provide all six sensor readings."
                ),
            }

        return {"available": True, "diagnostic": latest_diagnostic}

    if name == "run_full_diagnostic":
        try:
            readings = SensorInput(**arguments).model_dump()
        except Exception as exc:
            return {
                "success": False,
                "error": f"Sensor readings failed validation: {exc}",
            }

        result = coordinator.analyse(readings)

        return {
            "success": True,
            "diagnostic": result,
            "agents_executed": [
                agent["name"] for agent in result.get("agents", [])
            ],
        }

    return {"success": False, "error": "Unknown AutoGuard tool."}


@app.post("/api/chat")
def chat(request: ChatRequest):
    api_key = os.getenv("GROQ_API_KEY")

    if not api_key:
        raise HTTPException(
            status_code=503,
            detail=(
                "The AI chat needs a Groq API key. Add GROQ_API_KEY to "
                "the project's .env file, then restart AutoGuard."
            ),
        )

    conversation = []

    for message in request.messages[-20:]:
        if message.role not in ("user", "assistant"):
            raise HTTPException(
                status_code=400,
                detail="Invalid chat message role.",
            )

        conversation.append(
            {"role": message.role, "content": message.content}
        )

    if not conversation or conversation[-1]["role"] != "user":
        raise HTTPException(
            status_code=400,
            detail="The latest chat message must be from the user.",
        )

    latest_diagnostic = _diagnostic_for_chat(request.diagnostic)

    diagnostic_note = (
        "A dashboard diagnostic is available. Use get_latest_diagnostic when it is relevant."
        if latest_diagnostic
        else "No dashboard diagnostic is currently available. Do not claim that a diagnostic has been run."
    )

    system_prompt = (
        "You are AutoGuard Assistant, the conversational interface and "
        "orchestrator for an educational vehicle predictive-maintenance "
        "prototype. Answer automotive questions naturally. You have tools "
        "that connect you to AutoGuard's five specialist agents. When a user "
        "asks about their latest report, retrieve it with get_latest_diagnostic "
        "rather than guessing. When the user provides all six sensor readings "
        "and asks for analysis, run run_full_diagnostic; this executes all five "
        "agents and returns their outputs. Never invent sensor readings or "
        "claim an agent ran unless the tool confirms it. Explain which agents "
        "contributed and summarise their findings in plain language. "
        "Distinguish the classifier's model score from real-world probability. "
        "The dataset is synthetic, and the risk score is an illustrative "
        "heuristic, not a calibrated failure probability or remaining-useful-life "
        "estimate. This is not a certified vehicle diagnostic system. For "
        "overheating, persistent oil-pressure warnings, brake problems, or "
        "other immediate safety concerns, advise stopping safely and seeking "
        "qualified mechanical help; never encourage unsafe driving. "
        + diagnostic_note
    )

    messages = [{"role": "system", "content": system_prompt}] + conversation
    model_name = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
    tools_used = []

    try:
        # Bound the number of tool rounds to prevent runaway tool loops.
        for _ in range(4):
            payload = {
                "model": model_name,
                "messages": messages,
                "tools": CHAT_TOOLS,
                "tool_choice": "auto",
                "temperature": 0.4,
            }

            result = _call_groq(payload, api_key)

            assistant_message = result["choices"][0]["message"]
            tool_calls = assistant_message.get("tool_calls") or []

            if not tool_calls:
                answer = (assistant_message.get("content") or "").strip()

                if not answer:
                    raise ValueError("The AI returned an empty response.")

                return {
                    "reply": answer,
                    "model": model_name,
                    "agents_used": tools_used,
                    "orchestration": "tool-enabled",
                }

            messages.append(assistant_message)

            for tool_call in tool_calls:
                function = tool_call.get("function", {})
                name = function.get("name", "")

                try:
                    arguments = json.loads(
                        function.get("arguments") or "{}"
                    )
                except json.JSONDecodeError:
                    arguments = {}

                tool_result = _execute_chat_tool(
                    name,
                    arguments,
                    latest_diagnostic,
                )

                if name == "run_full_diagnostic" and tool_result.get("success"):
                    tools_used = tool_result.get("agents_executed", [])
                    latest_diagnostic = tool_result.get("diagnostic")

                elif (
                    name == "get_latest_diagnostic"
                    and tool_result.get("available")
                ):
                    tools_used = [
                        agent.get("name")
                        for agent in latest_diagnostic.get("agents", [])
                    ]

                messages.append(
                    {
                        "role": "tool",
                        "tool_call_id": tool_call["id"],
                        "content": json.dumps(
                            tool_result,
                            ensure_ascii=False,
                        ),
                    }
                )

        raise HTTPException(
            status_code=502,
            detail=(
                "AutoGuard's AI orchestration reached its tool-call limit. "
                "Please try a more focused question."
            ),
        )

    except urllib.error.HTTPError as exc:
        raw_details = getattr(exc, "groq_error_body", "")

        try:
            parsed = json.loads(raw_details) if raw_details else {}
            details = parsed.get("error", {}).get("message", raw_details)
        except Exception:
            details = raw_details

        if exc.code == 401:
            detail = "Groq rejected the API key. Check GROQ_API_KEY in your .env file."

        elif exc.code == 403:
            detail = (
                f"Groq denied this chat request (403): "
                f"{details or 'Access denied by Groq.'}"
            )

        elif exc.code == 429:
            detail = (
                "Groq rate limit or free-tier quota reached: "
                f"{details or 'Please wait and retry, or check your Groq console limits.'}"
            )

        elif exc.code in (400, 404, 422):
            detail = (
                f"Groq rejected the configured model or tool request "
                f"({exc.code}). Check GROQ_MODEL and its tool-calling support. "
                f"{details}"
            )

        else:
            detail = f"Groq API error ({exc.code}): {details}"

        raise HTTPException(status_code=502, detail=detail)

    except urllib.error.URLError:
        raise HTTPException(
            status_code=502,
            detail="Could not reach Groq. Check your internet connection and try again.",
        )

    except (KeyError, IndexError, ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=502,
            detail=f"The AI service returned an unexpected response: {exc}",
        )


@app.post("/api/analyse")
def analyse(data: SensorInput):
    return coordinator.analyse(data.model_dump())


@app.get("/api/sample")
def sample():
    return {
        "engine_temperature": 92.0,
        "oil_pressure": 42.0,
        "rpm": 1800.0,
        "vibration": 1.1,
        "coolant_temperature": 88.0,
        "battery_voltage": 13.8,
    }


@app.get("/api/scenario/{name}")
def scenario(name: str):
    base = {
        "engine_temperature": 92.0,
        "oil_pressure": 42.0,
        "rpm": 1800.0,
        "vibration": 1.1,
        "coolant_temperature": 88.0,
        "battery_voltage": 13.8,
    }

    scenarios = {
        "normal": {},
        "overheating": {
            "engine_temperature": 121,
            "coolant_temperature": 115,
        },
        "low-oil": {"oil_pressure": 13},
        "misfire": {"vibration": 4.4, "rpm": 1250},
        "cooling": {
            "engine_temperature": 108,
            "coolant_temperature": 112,
        },
    }

    if name not in scenarios:
        raise HTTPException(status_code=404, detail="Unknown scenario")

    base.update(scenarios[name])

    # Add small variation for a more realistic educational demo.
    for key in base:
        base[key] = round(float(base[key]) * random.uniform(0.985, 1.015), 1)

    return base


@app.post("/api/upload-csv")
async def upload_csv(file: UploadFile = File(...)):
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a CSV file.",
        )

    try:
        df = pd.read_csv(file.file)

        aliases = {
            "engine_temperature": [
                "engine_temperature",
                "Engine Temperature",
                "engine_temp",
            ],
            "oil_pressure": ["oil_pressure", "Oil Pressure"],
            "rpm": ["rpm", "Engine RPM", "engine_rpm"],
            "vibration": ["vibration", "Vibration"],
            "coolant_temperature": [
                "coolant_temperature",
                "Coolant Temperature",
                "coolant_temp",
            ],
            "battery_voltage": ["battery_voltage", "Battery Voltage"],
        }

        row = {}

        for target, candidates in aliases.items():
            found = next(
                (column for column in candidates if column in df.columns),
                None,
            )

            if found is None:
                raise ValueError(f"Missing column: {target}")

            row[target] = float(df.iloc[-1][found])

            if not math.isfinite(row[target]):
                raise ValueError(f"Invalid numeric value in {target}")

        validated = SensorInput(**row).model_dump()
        return coordinator.analyse(validated)

    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"Could not analyse CSV: {exc}",
        )
