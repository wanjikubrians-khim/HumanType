import os
import sys
import json
import email
import tempfile
import threading
import webbrowser
from http.server import HTTPServer, SimpleHTTPRequestHandler
from urllib.parse import urlparse

from engine.state import session_manager
from engine.parser import parse_document

PORT = 8765
if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, 'static')


class HumanTypeHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == '/api/status':
            self._send_json(session_manager.get_status())
        elif parsed.path == '/' or parsed.path == '/index.html':
            self.path = '/index.html'
            super().do_GET()
        else:
            super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)

        if parsed.path == '/api/start':
            try:
                length = int(self.headers.get('Content-Length', 0))
                body = self.rfile.read(length).decode('utf-8')
                data = json.loads(body)

                text = data.get('text', '').strip()
                if not text:
                    self._send_json({'success': False, 'error': 'Document text is empty'}, status=400)
                    return

                target_wpm = float(data.get('target_wpm', 55))
                variance = float(data.get('variance', 0.35))
                typo_rate = float(data.get('typo_rate', 0.02))
                thinking_pauses = bool(data.get('thinking_pauses', True))
                countdown_seconds = int(data.get('countdown_seconds', 5))

                success = session_manager.start(
                    text=text,
                    target_wpm=target_wpm,
                    variance=variance,
                    typo_rate=typo_rate,
                    thinking_pauses=thinking_pauses,
                    countdown_seconds=countdown_seconds
                )

                if success:
                    self._send_json({'success': True, 'message': 'Typing session started'})
                else:
                    self._send_json({'success': False, 'error': 'A session is already running'}, status=409)

            except Exception as e:
                self._send_json({'success': False, 'error': str(e)}, status=500)

        elif parsed.path == '/api/pause':
            ok = session_manager.pause()
            self._send_json({'success': ok})

        elif parsed.path == '/api/resume':
            ok = session_manager.resume()
            self._send_json({'success': ok})

        elif parsed.path == '/api/cancel':
            ok = session_manager.cancel()
            self._send_json({'success': ok})

        elif parsed.path == '/api/upload':
            try:
                content_type = self.headers.get('Content-Type', '')
                if not content_type.startswith('multipart/form-data'):
                    self._send_json({'success': False, 'error': 'Invalid content type'}, status=400)
                    return

                length = int(self.headers.get('Content-Length', 0))
                body = self.rfile.read(length)

                raw_email = f"Content-Type: {content_type}\r\n\r\n".encode('latin-1') + body
                msg = email.message_from_bytes(raw_email)

                filename = None
                file_payload = None

                for part in msg.walk():
                    fn = part.get_filename()
                    if fn:
                        filename = fn
                        file_payload = part.get_payload(decode=True)
                        break

                if not filename or file_payload is None:
                    self._send_json({'success': False, 'error': 'No file uploaded'}, status=400)
                    return

                ext = os.path.splitext(filename)[1].lower()
                with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as tmp:
                    tmp.write(file_payload)
                    tmp_path = tmp.name

                try:
                    extracted_text = parse_document(tmp_path)
                    self._send_json({
                        'success': True,
                        'filename': filename,
                        'text': extracted_text,
                        'word_count': len(extracted_text.split()),
                        'char_count': len(extracted_text)
                    })
                finally:
                    if os.path.exists(tmp_path):
                        os.remove(tmp_path)

            except Exception as e:
                self._send_json({'success': False, 'error': str(e)}, status=500)

        else:
            self._send_json({'error': 'Not found'}, status=404)

    def _send_json(self, data: dict, status: int = 200):
        body = json.dumps(data).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        # Silence standard HTTP access logging to keep terminal clean
        pass


def run_server(port: int = PORT, auto_open: bool = True):
    server_address = ('127.0.0.1', port)
    try:
        httpd = HTTPServer(server_address, HumanTypeHandler)
    except OSError:
        port = port + 1
        server_address = ('127.0.0.1', port)
        httpd = HTTPServer(server_address, HumanTypeHandler)

    url = f"http://127.0.0.1:{port}"
    print(f"\n=======================================================")
    print(f"  HumanType - Authentic Document Keystroke Simulator  ")
    print(f"=======================================================")
    print(f"  Interactive Web UI running at: {url}")
    print(f"  Press Ctrl+C in this terminal to stop.")
    print(f"=======================================================\n")

    if auto_open:
        def _open():
            import time
            time.sleep(0.5)
            try:
                webbrowser.open(url)
            except Exception:
                pass
        threading.Thread(target=_open, daemon=True).start()

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down HumanType server...")
        httpd.server_close()


if __name__ == '__main__':
    run_server()
