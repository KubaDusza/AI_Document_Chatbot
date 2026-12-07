"""Stand-in for transformers.pipeline("text-classification", model="j-hartmann/emotion-english-distilroberta-base"):
the same labels and answer shape, classified by a small Bedrock model through handler.py."""

import backend


def pipeline(task=None, model=None, top_k=1, **kwargs):
    def classify(text):
        return [[{"label": backend.post({"action": "emotion", "text": str(text)})["label"], "score": 1.0}]]
    return classify
