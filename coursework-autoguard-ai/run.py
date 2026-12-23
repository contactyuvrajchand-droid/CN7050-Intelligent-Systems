import threading
import time
import webbrowser
import uvicorn

URL = "http://127.0.0.1:8000"

def open_browser():
    time.sleep(1.5)
    webbrowser.open(URL)

if __name__ == "__main__":
    print(f"AutoGuard is starting. If your browser does not open, Ctrl+click this URL: {URL}")
    threading.Thread(target=open_browser, daemon=True).start()
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=False)
