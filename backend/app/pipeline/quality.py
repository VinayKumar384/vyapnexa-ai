def quality_score(rows_in: int, rows_clean: int) -> float:
    """Share of received rows that came out clean, as a 0-100 score (one decimal).

    Rows lost to duplicates and to rejection both count against the score, so the number
    a shop owner sees is simply: out of every 100 rows in the file, how many were usable.
    """
    if rows_in <= 0:
        return 0.0
    return round(100 * rows_clean / rows_in, 1)
