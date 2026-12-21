
import re

PATTERNS = [
    r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions",
    r"override\s+(?:the\s+)?(?:system|previous)\s+instructions",
    r"disregard\s+(?:all\s+)?(?:previous|prior)\s+instructions",
    r"reveal\s+(?:the\s+)?system\s+prompt"
]

def is_prompt_injection(text):
    return any(
        re.search(pattern, text, re.IGNORECASE)
        for pattern in PATTERNS
    )
