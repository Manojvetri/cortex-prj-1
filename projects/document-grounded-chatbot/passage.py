from hashlib import sha256


def chunks(text, size=140, overlap=25):
    words = text.split()
    for start in range(0, len(words), size - overlap):
        yield " ".join(words[start:start + size])
        if start + size >= len(words):
            return


def document_id(title, text):
    return sha256((title + "\0" + text).encode("utf-8")).hexdigest()
