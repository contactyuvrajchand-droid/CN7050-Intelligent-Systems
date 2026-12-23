AUTOGUARD FRONTEND PATCH

This package contains the three frontend files:
- frontend/index.html
- frontend/styles.css
- frontend/app.js

How to apply:
1. Stop the running AutoGuard server with Ctrl+C in the terminal.
2. In VS Code, open your actual project folder:
   C:\Users\Me\Downloads\AutoGuard_AI\AutoGuard_AI
3. Replace the three files inside its frontend folder with the matching files from this package.
4. Save all files.
5. In the project-root terminal (the folder containing run.py), run:
   python run.py
6. Open http://127.0.0.1:8000 and hard-refresh with Ctrl+Shift+R.

The patch keeps the existing dashboard and chat API calls. It adds explicit sidebar navigation behaviour and visible/focus styling for the AI Chat link.

Important:
- Keep your existing backend folder and .env file.
- Never share your OpenAI API key.
