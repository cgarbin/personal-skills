INDEX_FORMAT = 1


def build_index(path, retriever):
    if retriever != "bm25":
        raise ValueError(f"unknown retriever: {retriever}")
    ...


def search(index, question, k):
    ...
