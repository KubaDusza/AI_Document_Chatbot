"""Serverless port of Ducky AI (AWS Lambda + Amazon Bedrock).

The original Streamlit app (app.py, modules/) is unchanged. The page (index.html) reads the PDFs in the browser
and splits them into chunks with the sizes from constants.py, then calls this handler with one of three actions:
  embed   chunk texts -> vectors (was OpenAI embeddings into FAISS; now Titan Text Embeddings V2, kept in the browser)
  query   chat history -> the rephrased search query and its vector (REPHRASE_QUESTION_INSTRUCTION_TEXT), plus the
          duck mood of the question (was a local PyTorch emotion model, now a short Bedrock call)
  answer  chat history + the K most similar chunks the page found -> Ducky's answer (WHOAMI prompt)

Environment: MODEL (default eu.amazon.nova-lite-v1:0), SMALL_MODEL (default eu.amazon.nova-micro-v1:0),
EMBED_MODEL (default amazon.titan-embed-text-v2:0), USAGE_BUCKET, DAILY_LIMIT and DAILY_CHUNK_LIMIT.
"""

import json
import os
from datetime import datetime, timezone

import boto3

from constants import (CHUNK_OVERLAP, CHUNK_SIZE, K, MAIN_ICON, MAX_NUM_DOCUMENTS, NAME_OF_THE_SITE,
                       FIRST_MESSAGE, REPHRASE_QUESTION_INSTRUCTION_TEXT, SLIDING_CHAT_WINDOW_SIZE, WHOAMI)

bedrock = boto3.client("bedrock-runtime")
s3 = boto3.client("s3")
MODEL = os.environ.get("MODEL", "eu.amazon.nova-lite-v1:0")
SMALL_MODEL = os.environ.get("SMALL_MODEL", "eu.amazon.nova-micro-v1:0")
EMBED_MODEL = os.environ.get("EMBED_MODEL", "amazon.titan-embed-text-v2:0")
USAGE_BUCKET = os.environ.get("USAGE_BUCKET", "")
DAILY_LIMIT = int(os.environ.get("DAILY_LIMIT", "200"))
DAILY_CHUNK_LIMIT = int(os.environ.get("DAILY_CHUNK_LIMIT", "1000"))
EMOTIONS = {'anger': '🤬', 'disgust': '🤢', 'fear': '😨', 'joy': '😀', 'neutral': '🙂', 'sadness': '😭', 'surprise': '😲'}


def respond(status, value):
    return {"statusCode": status, "headers": {"Content-Type": "application/json", "Cache-Control": "no-store"},
            "body": json.dumps(value, ensure_ascii=False)}


def spend(kind, amount, limit):
    """Count today's use in S3 and refuse past the cap, so a public demo can't run up a bill."""
    if not USAGE_BUCKET:
        return True
    key = f"demo-usage/ducky/{kind}/{datetime.now(timezone.utc):%Y-%m-%d}"
    try:
        count = int(s3.get_object(Bucket=USAGE_BUCKET, Key=key)["Body"].read())
    except s3.exceptions.NoSuchKey:
        count = 0
    if count + amount > limit:
        return False
    s3.put_object(Bucket=USAGE_BUCKET, Key=key, Body=str(count + amount).encode())
    return True


def converse(system, messages, model=MODEL, max_tokens=800, temperature=0.7):
    answer = bedrock.converse(modelId=model, system=[{"text": system}], messages=messages,
                              inferenceConfig={"maxTokens": max_tokens, "temperature": temperature})
    return "".join(block.get("text", "") for block in answer["output"]["message"]["content"])


def embed(text):
    body = json.dumps({"inputText": text[:40000], "dimensions": 512, "normalize": True})
    result = bedrock.invoke_model(modelId=EMBED_MODEL, body=body, contentType="application/json", accept="application/json")
    return json.loads(result["body"].read())["embedding"]


def mood(text):
    """Was utils/emotion_classification.py (j-hartmann/emotion-english-distilroberta-base)."""
    word = converse("Classify the emotion of the user's message as exactly one of: anger, disgust, fear, joy, "
                    "neutral, sadness, surprise. Answer with that one word only.",
                    [{"role": "user", "content": [{"text": text[:2000]}]}], model=SMALL_MODEL, max_tokens=5)
    return EMOTIONS.get(word.strip().lower().strip("."), EMOTIONS["neutral"])


def chat_window(history):
    window = [m for m in history if m.get("role") in ("user", "assistant") and isinstance(m.get("content"), str)]
    window = window[-SLIDING_CHAT_WINDOW_SIZE:]
    while window and window[0]["role"] != "user":  # Bedrock wants the history to start with the user
        window = window[1:]
    return [{"role": m["role"], "content": [{"text": m["content"][:8000] or "…"}]} for m in window]


def handler(event, context):
    if event["requestContext"]["http"]["method"] == "GET":
        return respond(200, {"name": NAME_OF_THE_SITE, "icon": MAIN_ICON, "chunk_size": CHUNK_SIZE,
                             "chunk_overlap": CHUNK_OVERLAP, "k": K, "max_documents": MAX_NUM_DOCUMENTS,
                             "first_message": FIRST_MESSAGE})
    try:
        body = json.loads(event.get("body") or "{}")
        action = body["action"]
    except (ValueError, KeyError, TypeError):
        return respond(400, {"error": "Bad request."})

    if action == "embed":
        texts = [str(t) for t in body.get("texts", [])][:20]
        if not texts:
            return respond(400, {"error": "No text."})
        if not spend("chunks", len(texts), DAILY_CHUNK_LIMIT):
            return respond(429, {"error": "The demo has read as many documents as it can today. Try again tomorrow."})
        return respond(200, {"vectors": [embed(t) for t in texts]})

    messages = chat_window(body.get("messages", []))
    if not messages or messages[-1]["role"] != "user":
        return respond(400, {"error": "Ask a question first."})

    if action == "query":
        if not spend("messages", 1, DAILY_LIMIT):
            return respond(429, {"error": "The demo has reached today's message limit. Try again tomorrow."})
        history = "\n".join(f'{m["role"]}: {m["content"][0]["text"]}' for m in messages)
        query = converse(REPHRASE_QUESTION_INSTRUCTION_TEXT, [{"role": "user", "content": [{"text": history}]}],
                         model=SMALL_MODEL, max_tokens=120, temperature=0.2).strip() or messages[-1]["content"][0]["text"]
        return respond(200, {"query": query, "vector": embed(query), "avatar": mood(messages[-1]["content"][0]["text"])})

    if action == "answer":
        if not spend("answers", 1, DAILY_LIMIT):
            return respond(429, {"error": "The demo has reached today's message limit. Try again tomorrow."})
        fragments = [str(f)[:CHUNK_SIZE + 200] for f in body.get("fragments", [])][:K]
        if fragments:
            docs = "\n".join("content of document fragment:\n" + f for f in fragments)
        else:
            docs = "there are no available documents from the user"
        system = WHOAMI + "\n" + docs + "\n### end of relevant documents. the next messages contain the chat history ###"
        return respond(200, {"reply": converse(system, messages), "avatar": MAIN_ICON})

    return respond(400, {"error": "Unknown action."})
