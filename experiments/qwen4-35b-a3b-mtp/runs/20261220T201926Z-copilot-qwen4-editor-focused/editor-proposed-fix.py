def unique_in_order(values):
    """Return unique integers in first-occurrence order without mutating input."""
    return list(dict.fromkeys(values))
