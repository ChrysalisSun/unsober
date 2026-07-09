"""起本地服务器 + 用 Chrome(CDP) 打开渲染页，接收录制的绿幕 webm。"""

import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parent
OUT = ROOT.parent.parent / "content" / "anim" / "avatar_green.webm"
PORT = 8765
received = threading.Event()


class Handler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def __init__(self, *args: object, **kwargs: object) -> None:
        super().__init__(*args, directory=str(ROOT), **kwargs)  # type: ignore[arg-type]

    def do_POST(self) -> None:
        if self.path == "/upload":
            length = int(self.headers["Content-Length"])
            OUT.parent.mkdir(parents=True, exist_ok=True)
            OUT.write_bytes(self.rfile.read(length))
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()
            received.set()
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, fmt: str, *args: object) -> None:
        pass


def main() -> None:
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        browser = p.chromium.connect_over_cdp("http://localhost:29229")
        context = browser.contexts[0]
        page = context.new_page()
        page.on("console", lambda m: print("console:", m.text))
        page.on("pageerror", lambda e: print("pageerror:", e))
        page.on("requestfailed", lambda r: print("requestfailed:", r.url, r.failure))
        page.on(
            "response",
            lambda r: print("http", r.status, r.url) if r.status >= 400 else None,
        )
        page.goto(f"http://127.0.0.1:{PORT}/index.html")
        ok = received.wait(timeout=120)
        status = page.locator("#status").text_content()
        print("status:", status)
        page.close()
    server.shutdown()
    if not ok:
        raise SystemExit("录制超时")
    print(f"已保存：{OUT}（{OUT.stat().st_size} 字节）")


if __name__ == "__main__":
    main()
