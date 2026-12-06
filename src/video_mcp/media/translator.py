"""Async chunked text & transcript translation for multi-language AI dubbing."""

from __future__ import annotations

import re

import httpx

from video_mcp.models import TranscriptSegment

_SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?।！？])\s+")
_CLAUSE_SPLIT_RE = re.compile(r"(?<=[,;:])\s+")


def split_text_chunks(text: str, max_chars: int = 420) -> list[str]:
    """Split arbitrarily long text into sentence/clause-aligned chunks <= `max_chars`."""
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return []
    if len(cleaned) <= max_chars:
        return [cleaned]

    def _split_long_piece(piece: str) -> list[str]:
        if len(piece) <= max_chars:
            return [piece]
        out: list[str] = []
        clauses = _CLAUSE_SPLIT_RE.split(piece)
        buf = ""
        for clause in clauses:
            if len(clause) > max_chars:
                if buf:
                    out.append(buf)
                    buf = ""
                words = clause.split(" ")
                wbuf = ""
                for w in words:
                    if not wbuf:
                        wbuf = w
                    elif len(wbuf) + 1 + len(w) <= max_chars:
                        wbuf = f"{wbuf} {w}"
                    else:
                        out.append(wbuf)
                        wbuf = w
                if wbuf:
                    out.append(wbuf)
            elif not buf:
                buf = clause
            elif len(buf) + 1 + len(clause) <= max_chars:
                buf = f"{buf} {clause}"
            else:
                out.append(buf)
                buf = clause
        if buf:
            out.append(buf)
        return out

    chunks: list[str] = []
    buf = ""
    for sent in _SENTENCE_SPLIT_RE.split(cleaned):
        sent = sent.strip()
        if not sent:
            continue
        if len(sent) > max_chars:
            if buf:
                chunks.append(buf)
                buf = ""
            chunks.extend(_split_long_piece(sent))
        elif not buf:
            buf = sent
        elif len(buf) + 1 + len(sent) <= max_chars:
            buf = f"{buf} {sent}"
        else:
            chunks.append(buf)
            buf = sent
    if buf:
        chunks.append(buf)
    return chunks


async def _translate_chunk_google(
    client: httpx.AsyncClient, chunk: str, target_language: str, source_language: str
) -> str | None:
    try:
        resp = await client.get(
            "https://translate.googleapis.com/translate_a/single",
            params={
                "client": "gtx",
                "sl": source_language,
                "tl": target_language,
                "dt": "t",
                "q": chunk,
            },
        )
        if resp.status_code == 200:
            data = resp.json()
            if isinstance(data, list) and data and isinstance(data[0], list):
                parts = [
                    str(item[0])
                    for item in data[0]
                    if isinstance(item, list) and item and item[0] is not None
                ]
                joined = "".join(parts).strip()
                if joined:
                    return joined
    except Exception:
        pass
    return None


async def _translate_chunk_mymemory(
    client: httpx.AsyncClient, chunk: str, target_language: str, source_language: str
) -> str | None:
    try:
        src = "autodetect" if source_language == "auto" else source_language
        resp = await client.get(
            "https://api.mymemory.translated.net/get",
            params={"q": chunk[:490], "langpair": f"{src}|{target_language}"},
        )
        if resp.status_code == 200:
            data = resp.json()
            translated = str(
                (data.get("responseData") or {}).get("translatedText") or ""
            ).strip()
            # Reject MyMemory quota/error banner strings so they are never spoken aloud
            if translated and not translated.upper().startswith("MYMEMORY WARNING"):
                return translated
    except Exception:
        pass
    return None


async def translate_text(
    text: str, target_language: str, source_language: str = "auto"
) -> str:
    """Translate `text` into `target_language` in full (chunked, never truncated)."""
    cleaned = text.strip()
    src = source_language.split("-")[0].lower() if source_language else "auto"
    tgt = target_language.split("-")[0].lower()
    if not cleaned or (src != "auto" and src == tgt):
        return cleaned

    chunks = split_text_chunks(cleaned, max_chars=420)
    if not chunks:
        return cleaned

    translated_parts: list[str] = []
    async with httpx.AsyncClient(timeout=20.0) as client:
        for chunk in chunks:
            out = await _translate_chunk_google(client, chunk, tgt, src)
            if not out:
                out = await _translate_chunk_mymemory(client, chunk, tgt, src)
            translated_parts.append(out or chunk)
    return " ".join(translated_parts).strip()


async def translate_segments(
    segments: list[TranscriptSegment],
    target_language: str,
    source_language: str = "auto",
) -> list[TranscriptSegment]:
    """Translate each TranscriptSegment's text while preserving timing for synced captions & dubbing."""
    tgt = target_language.split("-")[0].lower()
    src = source_language.split("-")[0].lower() if source_language else "auto"
    if src != "auto" and src == tgt:
        return segments

    translated_segments: list[TranscriptSegment] = []
    for seg in segments:
        new_text = await translate_text(seg.text, target_language=tgt, source_language=src)
        translated_segments.append(
            TranscriptSegment(
                start=seg.start,
                end=seg.end,
                text=new_text,
                words=[],  # Clear source-language word timings so generate_srt splits translated text cleanly
            )
        )
    return translated_segments
