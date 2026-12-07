"""Backend of the serverless version (AWS Lambda + Amazon Bedrock), standing in for the OpenAI API.

The original app (app.py, modules/, utils/) runs unchanged in the visitor's browser with stlite (Streamlit on
Pyodide, see index.html). The few libraries that can't run there are replaced by small stand-ins in shims/, and
those call this function instead of OpenAI and the local models:
  chat        OpenAI chat.completions messages (and tools) -> Bedrock ConverseStream, sent back as OpenAI-style
              stream deltas, one JSON object per line
  embeddings  texts -> vectors (Titan Text Embeddings V2, was OpenAI embeddings)
  emotion     text -> one emotion label (was the local j-hartmann/emotion-english-distilroberta-base model)

Environment: MODEL (default eu.anthropic.claude-haiku-4-5-20251001-v1:0, standing in for GPT-4), SMALL_MODEL
(default eu.amazon.nova-micro-v1:0), EMBED_MODEL (default amazon.titan-embed-text-v2:0), and USAGE_BUCKET,
DAILY_LIMIT and DAILY_CHUNK_LIMIT, a daily cap so a public demo can't run up a bill.
"""

import json
import os
from datetime import datetime, timezone

import boto3

bedrock = boto3.client("bedrock-runtime")
s3 = boto3.client("s3")
MODEL = os.environ.get("MODEL", "eu.anthropic.claude-haiku-4-5-20251001-v1:0")
SMALL_MODEL = os.environ.get("SMALL_MODEL", "eu.amazon.nova-micro-v1:0")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "amazon.titan-embed-text-v2:0")
USAGE_BUCKET = os.environ.get("USAGE_BUCKET", "")
DAILY_LIMIT = int(os.environ.get("DAILY_LIMIT", "200"))
DAILY_CHUNK_LIMIT = int(os.environ.get("DAILY_CHUNK_LIMIT", "1000"))
APP = os.environ.get("AWS_LAMBDA_FUNCTION_NAME", "demo").rsplit("-", 1)[-1]
EMOTIONS = ["anger", "disgust", "fear", "joy", "neutral", "sadness", "surprise"]


def respond(status, value):
    return {"statusCode": status, "headers": {"Content-Type": "application/json", "Cache-Control": "no-store"},
            "body": json.dumps(value, ensure_ascii=False)}


def spend(kind, amount, limit):
    """Count today's use in S3 and refuse past the cap."""
    if not USAGE_BUCKET:
        return True
    key = f"demo-usage/{APP}/{kind}/{datetime.now(timezone.utc):%Y-%m-%d}"
    try:
        count = int(s3.get_object(Bucket=USAGE_BUCKET, Key=key)["Body"].read())
    except s3.exceptions.NoSuchKey:
        count = 0
    if count + amount > limit:
        return False
    s3.put_object(Bucket=USAGE_BUCKET, Key=key, Body=str(count + amount).encode())
    return True


def text_of(message):
    content = message.get("content")
    if isinstance(content, list):
        content = "".join(part.get("text", "") for part in content if isinstance(part, dict))
    return str(content or "")[:20000] or "…"


def to_bedrock(messages):
    """OpenAI messages -> Bedrock's system text and alternating user/assistant turns. Bedrock wants the turns to
    start with the user, so system messages, and assistant messages before the first user one (the document
    fragments), go into the system text in their order."""
    system, turns = [], []
    for message in messages:
        role, text = message.get("role"), text_of(message)
        if role == "system" or (role == "assistant" and not turns):
            system.append(text)
        elif role in ("user", "assistant"):
            if turns and turns[-1]["role"] == role:
                turns[-1]["content"].append({"text": text})
            else:
                turns.append({"role": role, "content": [{"text": text}]})
    if not turns or turns[-1]["role"] != "user":
        raise ValueError("Ask a question first.")
    return [{"text": "\n\n".join(system)}] if system else [], turns


def tool_config(tools):
    """OpenAI tools -> Bedrock toolConfig. OpenAI tolerated "required" names that aren't properties; Bedrock doesn't."""
    specs = []
    for tool in tools or []:
        function = tool.get("function", {})
        schema = dict(function.get("parameters") or {"type": "object", "properties": {}})
        if "required" in schema:
            schema["required"] = [name for name in schema["required"] if name in schema.get("properties", {})]
        specs.append({"toolSpec": {"name": function["name"], "description": function.get("description") or function["name"],
                                   "inputSchema": {"json": schema}}})
    return {"toolConfig": {"tools": specs}} if specs else {}


def chat(body):
    """chat.completions.create(stream=True), as OpenAI-style deltas: {"content"}, {"tool_calls"}, {"finish_reason"}."""
    system, turns = to_bedrock(body.get("messages", []))
    if not spend("messages", 1, DAILY_LIMIT):
        yield {"error": "The demo has reached today's message limit. Try again tomorrow."}
        return
    temperature = min(max(float(body.get("temperature", 1.0)), 0.0), 1.0)
    stream = bedrock.converse_stream(modelId=MODEL, system=system, messages=turns, **tool_config(body.get("tools")),
                                     inferenceConfig={"maxTokens": 1500, "temperature": temperature})["stream"]
    tools = {}
    for event in stream:
        if "contentBlockStart" in event:
            start = event["contentBlockStart"]
            if "toolUse" in start.get("start", {}):
                index = tools.setdefault(start["contentBlockIndex"], len(tools))
                use = start["start"]["toolUse"]
                yield {"tool_calls": [{"index": index, "id": use["toolUseId"], "type": "function",
                                       "function": {"name": use["name"], "arguments": ""}}]}
        elif "contentBlockDelta" in event:
            block = event["contentBlockDelta"]
            delta = block["delta"]
            if "text" in delta:
                yield {"content": delta["text"]}
            elif "toolUse" in delta:
                yield {"tool_calls": [{"index": tools.get(block["contentBlockIndex"], 0),
                                       "function": {"name": None, "arguments": delta["toolUse"].get("input", "")}}]}
        elif "messageStop" in event:
            reason = event["messageStop"].get("stopReason")
            yield {"finish_reason": "tool_calls" if reason == "tool_use" else "length" if reason == "max_tokens" else "stop"}


def embed(text):
    body = json.dumps({"inputText": text[:40000], "dimensions": 512, "normalize": True})
    result = bedrock.invoke_model(modelId=EMBED_MODEL, body=body, contentType="application/json", accept="application/json")
    return json.loads(result["body"].read())["embedding"]


def emotion(text):
    answer = bedrock.converse(modelId=SMALL_MODEL, messages=[{"role": "user", "content": [{"text": text[:2000] or "…"}]}],
                              system=[{"text": "Classify the emotion of the user's message as exactly one of: "
                                               + ", ".join(EMOTIONS) + ". Answer with that one word only."}],
                              inferenceConfig={"maxTokens": 5, "temperature": 0})
    word = "".join(b.get("text", "") for b in answer["output"]["message"]["content"]).strip().lower().strip(".")
    return word if word in EMOTIONS else "neutral"


def handler(event, context):
    if event["requestContext"]["http"]["method"] == "GET":
        return respond(200, {"ok": True})
    try:
        body = json.loads(event.get("body") or "{}")
        action = body["action"]
    except (ValueError, KeyError, TypeError):
        return respond(400, {"error": "Bad request."})
    try:
        if action == "embeddings":
            texts = [str(t) for t in body.get("input", [])][:20]
            if not spend("chunks", len(texts), DAILY_CHUNK_LIMIT):
                return respond(429, {"error": "The demo has read as many documents as it can today. Try again tomorrow."})
            return respond(200, {"data": [embed(t) for t in texts]})
        if action == "emotion":
            return respond(200, {"label": emotion(str(body.get("text", "")))})
        if action == "chat":
            events = list(chat(body))
            if events and "error" in events[-1]:
                return respond(429, events[-1])
            return respond(200, {"events": events})
    except ValueError as error:
        return respond(400, {"error": str(error)})
    return respond(400, {"error": "Unknown action."})


def stream_events(raw):
    """For server.py: chat answers stream; the rest answer in one piece."""
    body = json.loads(raw or "{}")
    return chat(body) if body.get("action") == "chat" else None
