def score_pairs(model, question, passages):
    pairs = [(question, p["text"]) for p in passages]
    return model.predict(pairs)


def rerank(model, question, passages, top_n=50):
    candidates = passages[:top_n]
    scores = score_pairs(model, question, candidates)
    ranked = sorted(zip(candidates, scores), key=lambda x: x[1], reverse=True)
    return [p for p, _ in ranked]
