"""
localizer/aggregate.py

Turn chunk scores into a ranked list of files (the evaluation unit).
"""


def chunks_to_files(chunks, scores, how="max"):
    """Return [(file, score), ...] best first. Ties are broken by path so runs
    are deterministic.
      max  a file's score is its best chunk's score
      sum  a file's score is the sum of its chunks' positive scores
    """
    agg = {}
    for chunk, s in zip(chunks, scores):
        s = float(s)
        if how == "max":
            agg[chunk.file] = max(agg.get(chunk.file, float("-inf")), s)
        elif how == "sum":
            agg[chunk.file] = agg.get(chunk.file, 0.0) + max(s, 0.0)
        else:
            raise ValueError(f"unknown aggregation: {how}")
    return sorted(agg.items(), key=lambda kv: (-kv[1], kv[0]))
