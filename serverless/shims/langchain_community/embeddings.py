"""langchain_community.embeddings.OpenAIEmbeddings, through the openai stand-in (Titan embeddings on Bedrock)."""

import openai


class OpenAIEmbeddings:
    def __init__(self, *args, **kwargs):
        self.client = openai.OpenAI().embeddings

    def embed_documents(self, texts):
        texts = list(texts)
        vectors = [None] * len(texts)
        todo = [i for i, t in enumerate(texts) if t.strip()]
        if todo:  # an empty text gets no vector from Bedrock, and matches nothing anyway
            for i, item in zip(todo, self.client.create(input=[texts[i] for i in todo]).data):
                vectors[i] = item.embedding
        size = len(next((v for v in vectors if v is not None), [0] * 512))
        return [v if v is not None else [0.0] * size for v in vectors]

    def embed_query(self, text):
        return self.embed_documents([text])[0]
