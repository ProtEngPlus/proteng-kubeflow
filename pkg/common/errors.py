def describeError(err):
    # keep the exception type in the text, or an error like KeyError(0) reaches the user as just "0"
    name = type(err).__name__
    text = str(err).strip()
    if not text:
        return name
    return f"{name}: {text}"
