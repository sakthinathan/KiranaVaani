import json
from typing import Any, Dict
from fastapi import APIRouter, HTTPException

from backend.database import db_session
from backend.schemas.broadcasts import BroadcastCreateRequest
from backend.services.bulbul import PRO_VOICES, synthesize_bulbul_v4_pro
from backend.services.mayura import translate_with_mayura
from backend.utils.error_handler import SarvamServiceError, raise_http_from_sarvam

router = APIRouter(prefix="/api/broadcasts", tags=["Broadcast Campaigns"])


def _parse_broadcast_row(row) -> Dict[str, Any]:
    d = dict(row)
    for key in ("audio_urls", "request_ids", "warnings"):
        try:
            d[key] = json.loads(d.get(key) or "[]")
        except Exception:
            d[key] = []
    return d


@router.post("")
def create_broadcast(req: BroadcastCreateRequest):
    # Verify speaker compatibility with target language if in curated list
    voice_meta = next((v for v in PRO_VOICES if v["id"] == req.speaker), None)
    if voice_meta and voice_meta["language"] != req.language_code:
        # Allow en-IN/en-Hi expressive for hi-IN/en-IN, otherwise warn/block mismatch
        if not (req.speaker.startswith("ishita_enhi") and req.language_code in ("hi-IN", "en-IN")):
            raise HTTPException(
                status_code=422,
                detail=f"Speaker '{req.speaker}' ({voice_meta['language']}) is not compatible with target language '{req.language_code}'.",
            )

    try:
        with db_session() as conn:
            final_script = req.script_text
            translated_script = None

            if req.source_language and req.source_language != req.language_code:
                trans = translate_with_mayura(
                    conn=conn,
                    text=req.script_text,
                    source_language=req.source_language,
                    target_language=req.language_code,
                    scenario=f"broadcast_{req.scenario}",
                )
                translated_script = trans["translated_text"]
                final_script = translated_script

            tts_res = synthesize_bulbul_v4_pro(
                text=final_script,
                language_code=req.language_code,
                speaker=req.speaker,
                output_format=req.output_format,
                context_type=f"broadcast_{req.scenario}",
            )

            audio_urls = [c["audio_url"] for c in tts_res["chunks"]]
            cur = conn.cursor()
            cur.execute(
                """
                INSERT INTO broadcasts (
                    title, scenario, store_id, language_code, speaker, emotion,
                    script_text, translated_script, chunk_count, audio_urls,
                    request_ids, warnings, total_latency_ms, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    req.title,
                    req.scenario,
                    req.store_id,
                    req.language_code,
                    req.speaker,
                    req.emotion,
                    req.script_text,
                    translated_script,
                    tts_res["chunk_count"],
                    json.dumps(audio_urls),
                    json.dumps(tts_res["request_ids"]),
                    json.dumps(tts_res["warnings"]),
                    tts_res["total_latency_ms"],
                    "completed",
                ),
            )
            b_id = cur.lastrowid
            row = conn.execute("SELECT * FROM broadcasts WHERE id = ?", (b_id,)).fetchone()
            out = _parse_broadcast_row(row)
            out["chunks"] = tts_res["chunks"]
            return out
    except SarvamServiceError as exc:
        raise_http_from_sarvam(exc)


@router.get("")
def list_broadcasts():
    with db_session() as conn:
        rows = conn.execute(
            """
            SELECT b.*, s.name AS store_name
            FROM broadcasts b
            LEFT JOIN stores s ON b.store_id = s.id
            ORDER BY b.id DESC
            """
        ).fetchall()
        return {"broadcasts": [_parse_broadcast_row(r) for r in rows]}


@router.get("/{broadcast_id}")
def get_broadcast(broadcast_id: int):
    with db_session() as conn:
        row = conn.execute(
            """
            SELECT b.*, s.name AS store_name
            FROM broadcasts b
            LEFT JOIN stores s ON b.store_id = s.id
            WHERE b.id = ?
            """,
            (broadcast_id,),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail=f"Broadcast campaign {broadcast_id} not found")
        return _parse_broadcast_row(row)
