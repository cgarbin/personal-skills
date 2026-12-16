def chunk(text):
    return [block for block in text.split("\n\n") if block.strip()]
