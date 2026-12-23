AUTOGUARD AI — GROQ MIGRATION

This version keeps the existing FastAPI app, dashboard, ML models, five specialist agents, and local tool-calling loop. Only the LLM provider endpoint, key name, model setting, and provider-specific error messages were changed.

SETUP
1. Stop the old server with Ctrl+C.
2. Open this AutoGuard_AI folder in VS Code (the folder containing run.py).
3. Create a Groq API key at https://console.groq.com/keys.
4. Create/edit .env beside run.py with:
   GROQ_API_KEY=your_real_groq_key
   GROQ_MODEL=openai/gpt-oss-120b
5. Do not put the key in frontend files or share it.
6. In the project terminal run: python run.py
7. Hard-refresh the browser: Ctrl+Shift+R.
8. Check GET /api/chat/status; configured should be true and provider should be Groq.

The application uses Groq's OpenAI-compatible Chat Completions endpoint at https://api.groq.com/openai/v1/chat/completions. The two existing local functions remain: get_latest_diagnostic and run_full_diagnostic. The latter calls the existing AgentCoordinator, which runs all five diagnostic agents.

MODEL
Default model: openai/gpt-oss-120b. Groq's current documentation lists this model as supporting local tool use. If unavailable to your account or retired, choose a currently available Groq model with function/tool calling and update GROQ_MODEL.

FREE-TIER NOTE
Groq free access is subject to account/model rate limits and availability; it is not unlimited. Check your Groq console for current limits.

SECURITY / SCOPE
The key is read by the backend only. Existing sensor validation and diagnostic models are unchanged. The included ML dataset and risk score remain educational/synthetic, not certified vehicle diagnostics.
