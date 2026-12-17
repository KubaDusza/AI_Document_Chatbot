"""Stand-in for the openai package: OpenAI().chat.completions.create() with the same arguments and the same
shape of answer (stream chunks with choices[0].delta.content / .tool_calls), answered by Amazon Bedrock through
handler.py. The model name is ignored; handler.py picks the Bedrock model."""

import json
from types import SimpleNamespace

import backend

api_key = None


def _tool_call(call):
    function = call.get("function", {})
    return SimpleNamespace(index=call.get("index", 0), id=call.get("id"), type="function",
                           function=SimpleNamespace(name=function.get("name"), arguments=function.get("arguments")))


def _chunk(event):
    delta = SimpleNamespace(role="assistant", content=event.get("content"),
                            tool_calls=[_tool_call(c) for c in event["tool_calls"]] if event.get("tool_calls") else None)
    return SimpleNamespace(choices=[SimpleNamespace(index=0, delta=delta, finish_reason=event.get("finish_reason"))])


class _Completions:
    def create(self, model=None, messages=(), stream=False, temperature=1.0, tools=None, **kwargs):
        events = backend.stream({"action": "chat", "messages": list(messages), "temperature": temperature, "tools": tools})
        chunks = (_chunk(event) for event in events)
        if stream:
            return chunks
        content, calls, finish = "", {}, None
        for chunk in chunks:
            choice = chunk.choices[0]
            content += choice.delta.content or ""
            finish = choice.finish_reason or finish
            for call in choice.delta.tool_calls or []:
                whole = calls.setdefault(call.index, SimpleNamespace(id=call.id, type="function",
                                                                     function=SimpleNamespace(name=call.function.name, arguments="")))
                whole.function.arguments += call.function.arguments or ""
        message = SimpleNamespace(role="assistant", content=content or None, tool_calls=list(calls.values()) or None)
        return SimpleNamespace(choices=[SimpleNamespace(index=0, message=message, finish_reason=finish)])


class _Embeddings:
    def create(self, input, model=None, **kwargs):
        texts = [input] if isinstance(input, str) else list(input)
        vectors = []
        # server.py reads 200,000 bytes and handler.py takes at most 20 texts.
        # backend.py uses ASCII-escaped JSON, so a Unicode character can take 12 bytes.
        batch = []
        size = 0
        for text in texts:
            encoded_size = len(json.dumps(text)) + 2
            if batch and (len(batch) == 20 or size + encoded_size > 199_900):
                vectors.extend(backend.post({"action": "embeddings", "input": batch})["data"])
                batch = []
                size = 0
            batch.append(text)
            size += encoded_size
        if batch:
            vectors.extend(backend.post({"action": "embeddings", "input": batch})["data"])
        return SimpleNamespace(data=[SimpleNamespace(index=i, embedding=v) for i, v in enumerate(vectors)])


class OpenAI:
    def __init__(self, *args, **kwargs):
        self.chat = SimpleNamespace(completions=_Completions())
        self.embeddings = _Embeddings()
