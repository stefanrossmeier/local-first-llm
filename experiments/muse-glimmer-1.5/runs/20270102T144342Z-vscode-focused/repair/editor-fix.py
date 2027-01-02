def unique_in_order(values):
    """Return unique integers in first-occurrence order without mutating input."""
    seen = set()
    result = []
    for value in values:
        if value not in seen:
            seen.add(value)
            result.append(value)
    return result
