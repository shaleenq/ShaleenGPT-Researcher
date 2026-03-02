import re

def count_words(md: str) -> int:
    # Remove citation markers like [^1] and other minor markdown noise
    text = re.sub(r"\[\^\d+\]", "", md)
    text = re.sub(r"`[^`]*`", "", text)
    text = re.sub(r"#+\s*", "", text)
    words = re.findall(r"\b[\w'-]+\b", text)
    return len(words)
