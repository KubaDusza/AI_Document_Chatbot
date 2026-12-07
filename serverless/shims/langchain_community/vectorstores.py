"""langchain_community.vectorstores.FAISS, as a small in-memory index with NumPy (faiss doesn't run in the
browser). Same methods and attributes the app uses, and the same L2-distance search as FAISS's IndexFlatL2."""

import uuid
from types import SimpleNamespace

import numpy as np

from langchain.schema import Document


class FAISS:
    def __init__(self, embedding):
        self.embedding = embedding
        self.ids, self.vectors = [], np.zeros((0, 0), dtype="float32")
        self.docstore = SimpleNamespace(_dict={})

    @property
    def index(self):
        return SimpleNamespace(ntotal=len(self.ids))

    @property
    def index_to_docstore_id(self):
        return dict(enumerate(self.ids))

    @classmethod
    def from_texts(cls, texts, embedding, metadatas=None, **kwargs):
        store = cls(embedding)
        store.add_texts(texts, metadatas)
        return store

    def add_texts(self, texts, metadatas=None, **kwargs):
        texts = list(texts)
        metadatas = metadatas or [{} for _ in texts]
        vectors = np.array(self.embedding.embed_documents(texts), dtype="float32").reshape(len(texts), -1)
        ids = [str(uuid.uuid4()) for _ in texts]
        self.vectors = vectors if not self.ids else np.vstack([self.vectors, vectors])
        for id_, text, metadata in zip(ids, texts, metadatas):
            self.ids.append(id_)
            self.docstore._dict[id_] = Document(page_content=text, metadata=dict(metadata))
        return ids

    def delete(self, ids=None, **kwargs):
        remove = set(ids or [])
        missing = remove - set(self.ids)
        if missing:
            raise ValueError(f"Some specified ids do not exist in the current store. Ids not found: {missing}")
        keep = [i for i, id_ in enumerate(self.ids) if id_ not in remove]
        self.vectors = self.vectors[keep] if keep else np.zeros((0, self.vectors.shape[1] if self.vectors.ndim == 2 else 0), dtype="float32")
        self.ids = [self.ids[i] for i in keep]
        for id_ in remove:
            self.docstore._dict.pop(id_, None)
        return True

    def similarity_search(self, query, k=4, **kwargs):
        if not self.ids:
            return []
        vector = np.array(self.embedding.embed_query(query), dtype="float32")
        distances = ((self.vectors - vector) ** 2).sum(axis=1)
        return [self.docstore._dict[self.ids[i]] for i in np.argsort(distances)[:k]]
