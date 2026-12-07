"""HTTP calls from the browser (Pyodide) to handler.py, the Lambda function behind ./api.

Streamlit scripts are synchronous, so the calls block. With JavaScript Promise Integration (Chrome and Edge) the
answer is read as it streams, like the original read OpenAI's stream; elsewhere a synchronous request returns it
all at once."""

import json
import os

import js
from pyodide.ffi import to_js

try:
    from pyodide.ffi import can_run_sync, run_sync
except ImportError:  # older Pyodide
    def can_run_sync():
        return False
    run_sync = None

URL = open(os.path.join(os.path.dirname(__file__), "api_url.txt")).read().strip()


def _options(body):
    return to_js({"method": "POST", "headers": {"Content-Type": "application/json"}, "body": json.dumps(body)},
                 dict_converter=js.Object.fromEntries)


def _check(status, text):
    if status != 200:
        try:
            message = json.loads(text).get("error")
        except ValueError:
            message = None
        raise RuntimeError(message or f"The demo backend answered {status}.")


def _sync(body):
    request = js.XMLHttpRequest.new()
    request.open("POST", URL, False)
    request.setRequestHeader("Content-Type", "application/json")
    request.send(json.dumps(body))
    _check(request.status, request.responseText)
    return request.responseText


def post(body):
    """One JSON answer."""
    if can_run_sync():
        response = run_sync(js.fetch(URL, _options(body)))
        text = run_sync(response.text())
        _check(response.status, text)
    else:
        text = _sync(body)
    return json.loads(text)


def stream(body):
    """The JSON lines of a streamed answer, as they arrive."""
    def lines(text):
        for line in text.splitlines():
            if line.strip():
                event = json.loads(line)
                if "error" in event:
                    raise RuntimeError(event["error"])
                yield event

    if not can_run_sync():
        yield from lines(_sync(body))
        return
    response = run_sync(js.fetch(URL, _options(body)))
    if response.status != 200:
        _check(response.status, run_sync(response.text()))
    reader, decoder, buffer = response.body.getReader(), js.TextDecoder.new(), ""
    while True:
        part = run_sync(reader.read())
        if part.done:
            break
        buffer += decoder.decode(part.value, to_js({"stream": True}, dict_converter=js.Object.fromEntries))
        if "\n" in buffer:
            complete, buffer = buffer.rsplit("\n", 1)
            yield from lines(complete)
    yield from lines(buffer)
