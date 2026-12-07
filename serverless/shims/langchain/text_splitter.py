"""langchain.text_splitter.RecursiveCharacterTextSplitter, following langchain 0.1.9's algorithm (separators
"\n\n", "\n", " ", "", the separator kept at the start of the next piece, pieces stripped)."""

import re


def _split_with_regex(text, separator, keep_separator):
    if separator:
        if keep_separator:
            parts = re.split(f"({separator})", text)
            splits = [parts[i] + parts[i + 1] for i in range(1, len(parts) - 1, 2)]
            if len(parts) % 2 == 0:
                splits += parts[-1:]
            splits = [parts[0]] + splits
        else:
            splits = re.split(separator, text)
    else:
        splits = list(text)
    return [s for s in splits if s != ""]


class RecursiveCharacterTextSplitter:
    def __init__(self, chunk_size=4000, chunk_overlap=200, length_function=len, separators=None,
                 keep_separator=True, strip_whitespace=True, **kwargs):
        self._chunk_size, self._chunk_overlap = chunk_size, chunk_overlap
        self._length_function = length_function
        self._separators = separators or ["\n\n", "\n", " ", ""]
        self._keep_separator, self._strip_whitespace = keep_separator, strip_whitespace

    def _join_docs(self, docs, separator):
        text = separator.join(docs)
        if self._strip_whitespace:
            text = text.strip()
        return text or None

    def _merge_splits(self, splits, separator):
        separator_len = self._length_function(separator)
        docs, current, total = [], [], 0
        for d in splits:
            length = self._length_function(d)
            if total + length + (separator_len if current else 0) > self._chunk_size:
                if current:
                    doc = self._join_docs(current, separator)
                    if doc is not None:
                        docs.append(doc)
                    while total > self._chunk_overlap or (
                            total + length + (separator_len if current else 0) > self._chunk_size and total > 0):
                        total -= self._length_function(current[0]) + (separator_len if len(current) > 1 else 0)
                        current = current[1:]
            current.append(d)
            total += length + (separator_len if len(current) > 1 else 0)
        doc = self._join_docs(current, separator)
        if doc is not None:
            docs.append(doc)
        return docs

    def _split_text(self, text, separators):
        final, separator, new_separators = [], separators[-1], []
        for i, s in enumerate(separators):
            if s == "":
                separator = s
                break
            if re.search(re.escape(s), text):
                separator, new_separators = s, separators[i + 1:]
                break
        splits = _split_with_regex(text, re.escape(separator), self._keep_separator)
        good, merge_separator = [], "" if self._keep_separator else separator
        for s in splits:
            if self._length_function(s) < self._chunk_size:
                good.append(s)
            else:
                if good:
                    final.extend(self._merge_splits(good, merge_separator))
                    good = []
                final.extend(self._split_text(s, new_separators) if new_separators else [s])
        if good:
            final.extend(self._merge_splits(good, merge_separator))
        return final

    def split_text(self, text):
        return self._split_text(text, self._separators)
