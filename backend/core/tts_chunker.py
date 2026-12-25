import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

MAX_BULBUL_PRO_CHARS = 500

EMOTION_TAGS = ("happy", "sad", "angry", "fear", "confused", "lust", "whisper", "shout")
SOUND_TAGS = ("LAUGH", "CRY", "SIGH", "COUGH")

_ANGLE_TAG_RE = re.compile(r"<(/?)([a-zA-Z0-9_-]+)>")
_BRACKET_TAG_RE = re.compile(r"\[([A-Za-z0-9_-]+)\]")
# Sentence boundary splitter: keeps delimiter attached to the sentence
_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?।॥\n])\s+")
# Tokenize keeping tags intact as atomic tokens
_TOKEN_RE = re.compile(r"(</?[a-zA-Z0-9_-]+>|\[[A-Za-z0-9_-]+\]|\S+)")


@dataclass
class TagValidationResult:
    valid: bool
    errors: List[str]
    emotion_tags_found: List[str]
    sound_tags_found: List[str]


def validate_bulbul_tags(text: str) -> TagValidationResult:
    errors: List[str] = []
    emotions: List[str] = []
    sounds: List[str] = []

    for match in _ANGLE_TAG_RE.finditer(text):
        is_closing, tag_name = match.group(1), match.group(2)
        if tag_name not in EMOTION_TAGS:
            errors.append(
                f"Unsupported emotion tag '<{is_closing}{tag_name}>'. "
                f"Allowed: {', '.join(EMOTION_TAGS)}."
            )
        else:
            emotions.append(f"<{is_closing}{tag_name}>")

    for match in _BRACKET_TAG_RE.finditer(text):
        tag_name = match.group(1)
        if tag_name not in SOUND_TAGS:
            errors.append(
                f"Unsupported sound tag '[{tag_name}]'. "
                f"Allowed: {', '.join(SOUND_TAGS)}."
            )
        else:
            sounds.append(f"[{tag_name}]")

    return TagValidationResult(
        valid=len(errors) == 0,
        errors=errors,
        emotion_tags_found=emotions,
        sound_tags_found=sounds,
    )


def _track_open_emotions(text: str, initial_stack: Optional[List[str]] = None) -> List[str]:
    stack: List[str] = list(initial_stack or [])
    for match in _ANGLE_TAG_RE.finditer(text):
        is_closing, tag_name = match.group(1), match.group(2)
        if tag_name not in EMOTION_TAGS:
            continue
        if not is_closing:
            stack.append(tag_name)
        else:
            # Pop the most recent matching open tag if present
            for idx in range(len(stack) - 1, -1, -1):
                if stack[idx] == tag_name:
                    stack.pop(idx)
                    break
    return stack


def _split_oversized_sentence(sentence: str, max_len: int) -> List[str]:
    """Split a single sentence > max_len at word/tag boundaries without ever splitting a tag."""
    tokens = _TOKEN_RE.findall(sentence)
    parts: List[str] = []
    current = ""
    for tok in tokens:
        candidate = f"{current} {tok}".strip() if current else tok
        if len(candidate) <= max_len:
            current = candidate
        else:
            if current:
                parts.append(current)
            if len(tok) > max_len:
                # Extreme edge case: single non-tag word > max_len
                if _ANGLE_TAG_RE.fullmatch(tok) or _BRACKET_TAG_RE.fullmatch(tok):
                    raise ValueError(f"Tag {tok} exceeds max length {max_len}")
                for i in range(0, len(tok), max_len):
                    parts.append(tok[i : i + max_len])
                current = ""
            else:
                current = tok
    if current:
        parts.append(current)
    return parts


def chunk_text_for_bulbul(
    text: str,
    max_chars: int = MAX_BULBUL_PRO_CHARS,
    repeat_emotion_tags: bool = True,
) -> List[str]:
    """
    Split text into sentence-aware chunks <= max_chars (500 for Bulbul v4 Pro).
    - Never splits a tag.
    - Preserves emotion tags across chunk boundaries by closing open tags at
      the end of a chunk and re-opening them at the start of the next chunk.
    """
    cleaned = text.strip()
    if not cleaned:
        raise ValueError("Input text cannot be empty.")

    validation = validate_bulbul_tags(cleaned)
    if not validation.valid:
        raise ValueError(" ".join(validation.errors))

    if len(cleaned) <= max_chars:
        return [cleaned]

    raw_sentences = [s.strip() for s in _SENTENCE_SPLIT_RE.split(cleaned) if s.strip()]

    # Reserve space for potential closing/opening emotion tags
    # Worst case 1 open tag: </confused> (11 chars) + <confused> (10 chars)
    chunks: List[str] = []
    current_chunk = ""
    active_emotions: List[str] = []

    def _closing_suffix(emotions: List[str]) -> str:
        if not repeat_emotion_tags or not emotions:
            return ""
        return "".join(f"</{tag}>" for tag in reversed(emotions))

    def _opening_prefix(emotions: List[str]) -> str:
        if not repeat_emotion_tags or not emotions:
            return ""
        return "".join(f"<{tag}>" for tag in emotions)

    for sentence in raw_sentences:
        prefix = _opening_prefix(active_emotions) if not current_chunk else ""
        candidate_base = f"{current_chunk} {sentence}".strip() if current_chunk else f"{prefix}{sentence}".strip()
        end_emotions = _track_open_emotions(sentence, active_emotions if current_chunk else _track_open_emotions(prefix, []))
        # Actually track from chunk start:
        if current_chunk:
            chunk_emotions = _track_open_emotions(candidate_base)
        else:
            chunk_emotions = _track_open_emotions(candidate_base)
        suffix = _closing_suffix(chunk_emotions)

        if len(candidate_base) + len(suffix) <= max_chars:
            current_chunk = candidate_base
            active_emotions = chunk_emotions
        else:
            # Flush current_chunk if non-empty
            if current_chunk:
                flushed_emotions = _track_open_emotions(current_chunk)
                flushed = current_chunk + _closing_suffix(flushed_emotions)
                chunks.append(flushed)
                active_emotions = flushed_emotions
                current_chunk = ""

            # Now fit `sentence` into fresh chunk(s) with active_emotions prefix
            prefix = _opening_prefix(active_emotions)
            # Check if prefix + sentence + potential suffix fits
            test_emotions = _track_open_emotions(prefix + sentence)
            test_suffix = _closing_suffix(test_emotions)
            if len(prefix) + len(sentence) + len(test_suffix) <= max_chars:
                current_chunk = f"{prefix}{sentence}".strip()
                active_emotions = test_emotions
            else:
                # Sentence itself is oversized; reserve room for prefix & closing tags
                reserve = len(prefix) + 24
                sub_parts = _split_oversized_sentence(sentence, max(50, max_chars - reserve))
                for idx, part in enumerate(sub_parts):
                    part_prefix = _opening_prefix(active_emotions)
                    part_text = f"{part_prefix}{part}".strip()
                    part_emotions = _track_open_emotions(part_text)
                    if idx < len(sub_parts) - 1:
                        chunks.append(part_text + _closing_suffix(part_emotions))
                        active_emotions = part_emotions
                    else:
                        current_chunk = part_text
                        active_emotions = part_emotions

    if current_chunk:
        chunks.append(current_chunk)

    # Final safety assertion: never exceed max_chars
    for i, ch in enumerate(chunks):
        if len(ch) > max_chars:
            raise ValueError(f"Chunk {i} length {len(ch)} exceeds {max_chars} character limit.")

    return chunks
