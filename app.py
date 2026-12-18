import os, logging, signal, sys     # modules to read env vars, write log lines, react to docker signals, and stdout and exiting.
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PORT = int(os.environ.get("PORT", "8080"))      # read port environment variable, or uses 8080 if not set
VERSION = os.environ.get("APP_VERSION", "dev")  # reads APP_VERSION from environment, defaults to "dev".
logging.basicConfig(stream=sys.stdout, level=logging.INFO,
                    format="%(asctime)s - %(levelname)s - %(message)s")     # log lines to stdout

class Handler(BaseHTTPRequestHandler):
    # helper method to send status code with this body.
    def _send(self, code, body):
        data = body.encode()        # converts string into UTF-8 bytes since network connections carry bytes, and not text.
        self.send_response(code)    # writes status line, along with server and date headers. log_message is also called, logging each request.
        self.send_header("Content-type", "text/plain")  # tells client the body is plain text
        self.send_header("Content-length", str(len(data)))      # tells client length of bytes of body so complete response is known.
        self.end_headers()      # separates headers from the body
        self.wfile.write(data)      # writing the body bytes to connection.

    # method is how GET request is handled. This is how the template knows which code handles which http method
    def do_GET(self):
        if self.path == "/":
            self._send(200, f"Hello World! This is version {VERSION}\n")    # sends hello message with version
        elif self.path == "/health":
            self._send(200, "ok\n")     # 200 OK, succeeds only if the process can answer, and only answers when asked.
        else:
            self._send(404, "Not Found\n")      # default error page.

    # func to override built in python access logger to avoid writing to stderr in python base format.
    def log_message(self, fmt, *args):
        logging.info("%s %s", self.address_string(), fmt % args)    # each request written as a log line, Client ip, request and status.

# defining what to do when we reach a stop signal
def shutdown(signum, frame):
    logging.info("Received signal %s, shutting down", signum)       # logging that a shutdown was requested.
    sys.exit(0)     # exiting with code 0 -> normal exit

signal.signal(signal.SIGTERM, shutdown)     # shutdown runs when the process receives the SIGTERM, a signal that docker stop will send.
logging.info("starting on 0.0.0.0:%d version=%s", PORT, VERSION)        # log line for start up with port and version, time stamp measures recovery time.
ThreadingHTTPServer(("0.0.0.0", PORT), Handler).serve_forever()     # creating server on 0.0.0.0 and the port, and using Handler for each request. waits for requests forever.

