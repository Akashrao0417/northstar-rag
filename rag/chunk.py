"""Step 3 — Chunk: cut the text into small pieces (~500 characters).

Why small pieces? The search compares the question to each piece. A small piece is
"about" one thing, so the right one wins. A whole PDF is about everything, so it
matches everything a little.

Why overlap? If a key sentence sits on the border between two pieces, the overlap
makes sure at least one piece contains the whole sentence.
"""

CHUNK_SIZE = 500   # characters per piece
OVERLAP = 100      # characters shared between neighbouring pieces


def chunk_text(text, size=CHUNK_SIZE, overlap=OVERLAP):
    """Split text into ~size-character pieces that never cut a word in half."""
    text = " ".join(text.split())  # turn newlines and double spaces into single spaces
    chunks = []
    start = 0
    while start < len(text):
        end = start + size
        if end < len(text):
            # Back up to the last space so we don't cut a word in half.
            space = text.rfind(" ", start, end)
            if space > start:
                end = space
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        # Start the next piece `overlap` characters before this one ended,
        # moved forward to the start of a word.
        next_start = end - overlap
        if next_start > start:
            space = text.find(" ", next_start, end)
            if space != -1:
                next_start = space + 1
        else:
            next_start = end
        start = next_start
    return [c for c in chunks if c]


def chunk_pages(pages, size=CHUNK_SIZE, overlap=OVERLAP):
    """Chunk every page and keep track of where each piece came from."""
    chunks = []
    for page in pages:
        for i, piece in enumerate(chunk_text(page["text"], size, overlap)):
            chunks.append({
                "id": f"{page['source']}-p{page['page']}-c{i}",  # must be unique in the database
                "text": piece,
                "source": page["source"],
                "page": page["page"],
            })
    return chunks
