"""Fixed local destinations; no redirects, proxy forwarding or user-supplied URLs."""

import json
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

SERVICES = {
    "thermo": "http://127.0.0.1:8732",
    "copilot": "http://127.0.0.1:8765",
    "llm": "http://127.0.0.1:18735",
}


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def call(service, path, body=None, timeout=15):
    request = Request(
        SERVICES[service] + path,
        None if body is None else json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    with build_opener(ProxyHandler({}), NoRedirect()).open(
        request, timeout=timeout
    ) as response:
        return json.load(response)
