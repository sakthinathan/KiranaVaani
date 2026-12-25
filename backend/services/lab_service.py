import json
import re
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from backend.core.tts_chunker import (
    MAX_BULBUL_PRO_CHARS,
    chunk_text_for_bulbul,
    validate_bulbul_tags,
)
from backend.core.voice_validator import validate_pro_voice_language
from backend.database import db_session
from backend.services.bulbul import BULBUL_PRO_MODEL, GENERATED_AUDIO_DIR, synthesize_bulbul_v4_pro
from backend.utils.error_handler import SarvamServiceError

FMCG_PRONUNCIATION_CASES: List[Dict[str, str]] = [
    {"brand": "Surf Excel", "hi-IN": "<happy>दो केस Surf Excel 1kg तुरंत भेजें।</happy>", "ta-IN": "<happy>இரண்டு கேஸ் Surf Excel 1kg உடனே அனுப்பவும்.</happy>", "en-IN": "<happy>Please dispatch two cases of Surf Excel 1kg.</happy>"},
    {"brand": "Parle-G", "hi-IN": "पांच बॉक्स Parle-G बिस्कुट कन्फर्म हो गए हैं।", "ta-IN": "ஐந்து பாக்ஸ் Parle-G பிஸ்கட் உறுதி செய்யப்பட்டது.", "en-IN": "Five boxes of Parle-G biscuits are confirmed."},
    {"brand": "Good Day", "hi-IN": "<happy>तीन पैकेट Britannia Good Day काजू उपलब्ध हैं।</happy>", "ta-IN": "<happy>மூன்று பாக்கெட் Britannia Good Day முந்திரி உள்ளது.</happy>", "en-IN": "<happy>Three packets of Britannia Good Day Cashew are in stock.</happy>"},
    {"brand": "Aashirvaad Atta", "hi-IN": "चार बैग Aashirvaad Atta 5kg कल सुबह पहुंचेंगे।", "ta-IN": "நான்கு பை Aashirvaad Atta 5kg நாளை காலை வரும்.", "en-IN": "Four bags of Aashirvaad Atta 5kg will arrive tomorrow morning."},
    {"brand": "Tata Salt", "hi-IN": "दस पैकेट Tata Salt 1kg बिल में जोड़ दिए गए हैं।", "ta-IN": "பத்து பாக்கெட் Tata Salt 1kg பில்லில் சேர்க்கப்பட்டது.", "en-IN": "Ten packets of Tata Salt 1kg added to the invoice."},
    {"brand": "Maggi", "hi-IN": "<happy>दो बॉक्स Maggi मसाला नूडल्स डिस्पैच के लिए तैयार हैं।</happy>", "ta-IN": "<happy>இரண்டு பாக்ஸ் Maggi மசாலா நூடுல்ஸ் தயார்.</happy>", "en-IN": "<happy>Two boxes of Maggi Masala Noodles are ready for dispatch.</happy>"},
    {"brand": "Britannia", "hi-IN": "Britannia उत्पादों पर पांच प्रतिशत स्कीम लागू है।", "ta-IN": "Britannia பொருட்களுக்கு ஐந்து சதவீதம் தள்ளுபடி உண்டு.", "en-IN": "Five percent scheme applies to Britannia products."},
    {"brand": "Bru Coffee", "hi-IN": "छह जार Bru Coffee 100g स्टॉक में हैं।", "ta-IN": "ஆறு ஜார் Bru Coffee 100g கையிருப்பில் உள்ளது.", "en-IN": "Six jars of Bru Coffee 100g are in stock."},
    {"brand": "Colgate", "hi-IN": "बारह ट्यूब Colgate Strong Teeth 200g पैक हो गए हैं।", "ta-IN": "பன்னிரண்டு ட்யூப் Colgate Strong Teeth 200g பேக் செய்யப்பட்டது.", "en-IN": "Twelve tubes of Colgate Strong Teeth 200g are packed."},
    {"brand": "Vim", "hi-IN": "छत्तीस बार Vim Dishwash 200g का ऑर्डर कन्फर्म है।", "ta-IN": "முப்பத்தாறு பார் Vim Dishwash 200g ஆர்டர் உறுதி.", "en-IN": "Thirty-six bars of Vim Dishwash 200g order confirmed."},
]


def _parse_take(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    for key in ("request_ids", "audio_urls", "warnings", "chunk_latencies"):
        try:
            d[key] = json.loads(d.get(key) or "[]")
        except Exception:
            d[key] = []
    d["listened"] = bool(d.get("listened"))
    return d


def _parse_session(row: sqlite3.Row) -> Dict[str, Any]:
    d = dict(row)
    for key in ("emotion_tags", "sound_tags"):
        try:
            d[key] = json.loads(d.get(key) or "[]")
        except Exception:
            d[key] = []
    return d


def _check_ownership(session: Dict[str, Any], owner_id: Optional[str], is_admin: bool = False) -> None:
    if is_admin or owner_id is None:
        return
    if session.get("owner_id") != owner_id:
        raise SarvamServiceError(
            message="Access denied: lab session belongs to another user.",
            status_code=403,
            service="lab",
        )


def get_lab_session_detail(
    conn: sqlite3.Connection,
    session_id: int,
    owner_id: Optional[str] = None,
    is_admin: bool = False,
) -> Dict[str, Any]:
    row = conn.execute("SELECT * FROM lab_sessions WHERE id = ?", (session_id,)).fetchone()
    if not row:
        raise SarvamServiceError(message=f"Lab session {session_id} not found.", status_code=404, service="lab")
    session = _parse_session(row)
    _check_ownership(session, owner_id, is_admin)
    takes = conn.execute("SELECT * FROM lab_takes WHERE session_id = ? ORDER BY take_number", (session_id,)).fetchall()
    feedback = conn.execute("SELECT * FROM lab_feedback WHERE session_id = ? ORDER BY id DESC", (session_id,)).fetchall()
    session["takes"] = [_parse_take(t) for t in takes]
    session["feedback"] = [dict(f) for f in feedback]
    return session


def create_lab_session(
    conn: Optional[sqlite3.Connection],
    test_name: str,
    test_category: str,
    language_code: str,
    speaker: str,
    script_text: str,
    dict_id: Optional[str] = None,
    takes_count: int = 2,
    output_format: str = "wav",
    temperature: Optional[float] = None,
    pace: Optional[float] = None,
    owner_id: str = "admin",
) -> Dict[str, Any]:
    validate_pro_voice_language(speaker, language_code)
    tag_check = validate_bulbul_tags(script_text)
    if not tag_check.valid:
        raise SarvamServiceError(message=" ".join(tag_check.errors), status_code=422, service="lab")

    chunks_preview = chunk_text_for_bulbul(script_text, MAX_BULBUL_PRO_CHARS, repeat_emotion_tags=True)
    session_code = f"LAB-{uuid.uuid4().hex[:8].upper()}"

    # Short transaction 1: insert session metadata and release write lock before external API calls
    with db_session() as short_conn:
        cur = short_conn.cursor()
        cur.execute(
            """
            INSERT INTO lab_sessions (
                session_code, test_name, test_category, model, language_code,
                speaker, script_text, emotion_tags, sound_tags, dict_id,
                takes_count, chunk_count, owner_id, status
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session_code,
                test_name,
                test_category,
                BULBUL_PRO_MODEL,
                language_code,
                speaker,
                script_text,
                json.dumps(tag_check.emotion_tags_found),
                json.dumps(tag_check.sound_tags_found),
                dict_id,
                takes_count,
                len(chunks_preview),
                owner_id,
                "running",
            ),
        )
        session_id = cur.lastrowid

    # Execute external TTS calls outside SQLite write transaction; persist each take independently
    any_success = False
    for t_num in range(1, takes_count + 1):
        try:
            tts_res = synthesize_bulbul_v4_pro(
                text=script_text,
                language_code=language_code,
                speaker=speaker,
                output_format=output_format,
                dict_id=dict_id,
                temperature=temperature,
                pace=pace,
                context_type=f"lab_{test_category}",
                take_number=t_num,
            )
            any_success = True
            with db_session() as short_conn:
                short_conn.execute(
                    """
                    INSERT INTO lab_takes (
                        session_id, take_number, request_ids, audio_urls, warnings,
                        http_status, total_latency_ms, chunk_latencies, chunk_count, status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        session_id,
                        t_num,
                        json.dumps(tts_res["request_ids"]),
                        json.dumps([c["audio_url"] for c in tts_res["chunks"]]),
                        json.dumps(tts_res["warnings"]),
                        200,
                        tts_res["total_latency_ms"],
                        json.dumps([c["latency_ms"] for c in tts_res["chunks"]]),
                        tts_res["chunk_count"],
                        "completed",
                    ),
                )
        except SarvamServiceError as exc:
            with db_session() as short_conn:
                short_conn.execute(
                    """
                    INSERT INTO lab_takes (
                        session_id, take_number, http_status, error_message, status
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (session_id, t_num, exc.status_code, exc.message, "failed"),
                )
        except Exception as exc:
            # Persist unexpected generation failures without losing successful takes
            with db_session() as short_conn:
                short_conn.execute(
                    """
                    INSERT INTO lab_takes (
                        session_id, take_number, http_status, error_message, status
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (session_id, t_num, 500, f"Unexpected generation error: {exc}", "failed"),
                )

    final_status = "completed" if any_success else "failed"
    with db_session() as short_conn:
        short_conn.execute("UPDATE lab_sessions SET status = ? WHERE id = ?", (final_status, session_id))
        return get_lab_session_detail(short_conn, session_id)


def rate_lab_take(
    conn: sqlite3.Connection,
    session_id: int,
    take_number: int,
    pronunciation_score: Optional[int],
    naturalness_score: Optional[int],
    emotion_score: Optional[int],
    brand_score: Optional[int],
    overall_score: Optional[int],
    listened: bool,
    mark_preferred: bool,
) -> Dict[str, Any]:
    get_lab_session_detail(conn, session_id)
    take = conn.execute(
        "SELECT id FROM lab_takes WHERE session_id = ? AND take_number = ?",
        (session_id, take_number),
    ).fetchone()
    if not take:
        raise SarvamServiceError(message=f"Take {take_number} not found in session {session_id}.", status_code=404, service="lab")

    conn.execute(
        """
        UPDATE lab_takes
        SET pronunciation_score = COALESCE(?, pronunciation_score),
            naturalness_score = COALESCE(?, naturalness_score),
            emotion_score = COALESCE(?, emotion_score),
            brand_score = COALESCE(?, brand_score),
            overall_score = COALESCE(?, overall_score),
            listened = CASE WHEN ? THEN 1 ELSE listened END
        WHERE session_id = ? AND take_number = ?
        """,
        (
            pronunciation_score,
            naturalness_score,
            emotion_score,
            brand_score,
            overall_score,
            listened,
            session_id,
            take_number,
        ),
    )
    if mark_preferred:
        conn.execute("UPDATE lab_sessions SET preferred_take = ? WHERE id = ?", (take_number, session_id))
    return get_lab_session_detail(conn, session_id)


def add_lab_feedback(
    conn: sqlite3.Connection,
    session_id: int,
    take_number: Optional[int] = None,
    comment: Optional[str] = None,
    expected_behavior: Optional[str] = None,
    observed_behavior: Optional[str] = None,
    repro_steps: Optional[str] = None,
    suggested_improvement: Optional[str] = None,
    severity: str = "medium",
) -> Dict[str, Any]:
    get_lab_session_detail(conn, session_id)
    if take_number is not None and comment is not None:
        conn.execute(
            "UPDATE lab_takes SET comment = ? WHERE session_id = ? AND take_number = ?",
            (comment, session_id, take_number),
        )
    if expected_behavior or observed_behavior:
        conn.execute(
            """
            INSERT INTO lab_feedback (
                session_id, expected_behavior, observed_behavior,
                repro_steps, suggested_improvement, severity
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                session_id,
                expected_behavior or "",
                observed_behavior or "",
                repro_steps or "",
                suggested_improvement or "",
                severity,
            ),
        )
    return get_lab_session_detail(conn, session_id)


def delete_lab_session(conn: sqlite3.Connection, session_id: int) -> None:
    session = get_lab_session_detail(conn, session_id)
    for take in session.get("takes", []):
        for url in take.get("audio_urls", []):
            fname = Path(url).name
            fpath = GENERATED_AUDIO_DIR / fname
            if fpath.exists():
                try:
                    fpath.unlink()
                except OSError:
                    pass
    conn.execute("DELETE FROM lab_sessions WHERE id = ?", (session_id,))


def export_session_markdown(conn: sqlite3.Connection, session_id: int) -> str:
    s = get_lab_session_detail(conn, session_id)
    preferred_label = f"Take #{s['preferred_take']}" if s.get("preferred_take") else "Not selected"
    lines = [
        f"# Sarvam Bulbul v4 Pro — Beta Tester Feedback Report",
        "",
        "## Report Metadata",
        f"- **Project**: KiranaVaani Pro",
        f"- **Test Date**: {s['created_at']} (Exported {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')})",
        f"- **Session ID**: {s['session_code']} (DB #{s['id']})",
        f"- **Test Name / Category**: {s['test_name']} ({s['test_category']})",
        f"- **Model**: `{s['model']}`",
        f"- **SDK Version**: `sarvamai==0.1.54a1`",
        "",
        "## Test Configuration",
        f"- **Language**: `{s['language_code']}`",
        f"- **Speaker**: `{s['speaker']}`",
        f"- **Dictionary ID (`dict_id`)**: `{s['dict_id'] or 'None'}`",
        f"- **Emotion Tags**: {', '.join(s['emotion_tags']) or 'None'}",
        f"- **Sound Tags**: {', '.join(s['sound_tags']) or 'None'}",
        f"- **Chunking Config**: Sentence-aware, max {MAX_BULBUL_PRO_CHARS} chars/chunk, emotion tag continuity enabled ({s['chunk_count']} chunk(s))",
        "",
        "### Script",
        "```text",
        s["script_text"],
        "```",
        "",
        "## Results (Per Take)",
        f"- **Takes Requested**: {s['takes_count']}",
        f"- **Preferred Take**: {preferred_label}",
        "",
    ]
    for t in s["takes"]:
        eval_state = "Manually Rated" if t.get("overall_score") else ("Listened" if t.get("listened") else "Generated Only (Not Yet Listened)")
        lines.extend([
            f"### Take #{t['take_number']} — Status: `{t['status']}` ({eval_state})",
            f"- **HTTP Status**: {t['http_status']}",
            f"- **Request IDs**: {', '.join(t['request_ids']) or 'None'}",
            f"- **Total Latency**: {t['total_latency_ms']} ms",
            f"- **Chunk Latencies**: {t['chunk_latencies']}",
            f"- **Warnings**: {json.dumps(t['warnings']) if t['warnings'] else 'None'}",
            f"- **Errors**: {t.get('error_message') or 'None'}",
            f"- **Human Scores (1–5)**: Pronunciation={t.get('pronunciation_score') or 'N/A'}, Naturalness={t.get('naturalness_score') or 'N/A'}, Emotion={t.get('emotion_score') or 'N/A'}, Brand={t.get('brand_score') or 'N/A'}, Overall={t.get('overall_score') or 'N/A'}",
            f"- **Tester Comment**: {t.get('comment') or 'None'}",
            "",
        ])

    lines.append("## Beta Tester Feedback")
    if s["feedback"]:
        for f in s["feedback"]:
            lines.extend([
                f"- **Severity**: `{f['severity']}`",
                f"- **Expected Behavior**: {f['expected_behavior'] or 'N/A'}",
                f"- **Observed Behavior**: {f['observed_behavior'] or 'N/A'}",
                f"- **Reproducible Steps**: {f['repro_steps'] or 'N/A'}",
                f"- **Suggested Improvement**: {f['suggested_improvement'] or 'N/A'}",
                "",
            ])
    else:
        lines.append("- No formal bug/feedback notes recorded yet.\n")

    return "\n".join(lines)


def _strip_tags_for_compare(text: str) -> str:
    no_tags = re.sub(r"</?[a-zA-Z0-9_-]+>|\[[A-Za-z0-9_-]+\]", " ", text)
    return re.sub(r"\s+", " ", no_tags).strip()


def run_chunking_stress_suite(custom_text: Optional[str] = None) -> Dict[str, Any]:
    cases = [
        ("below_500", "<happy>नमस्ते! दो केस Surf Excel भेजें।</happy>"),
        ("exact_500", "a" * 500),
        ("above_500_emotion_continuity", "<happy>" + ("श्री मुरुगन स्टोर्स के लिए Surf Excel और Parle-G तैयार है। " * 12) + "</happy>"),
        ("multi_emotion_transitions", "<happy>बधाई हो!</happy> <sad>आटा स्टॉक में नहीं है। [SIGH]</sad> <happy>कल आ जाएगा।</happy>"),
        ("tamil_mixed_brands", "<happy>காவேரி ஸ்டோர்ஸ்: 2 case Surf Excel 1kg, 5 box Parle-G, 3 bag Aashirvaad Atta.</happy>"),
        ("oversized_single_token_sentence", "SurfExcel1kg " * 60),
    ]
    if custom_text:
        cases.append(("custom", custom_text))

    results = []
    for name, text in cases:
        chunks = chunk_text_for_bulbul(text, MAX_BULBUL_PRO_CHARS, repeat_emotion_tags=True)
        max_chunk_len = max(len(c) for c in chunks)
        joined_plain = _strip_tags_for_compare(" ".join(chunks))
        orig_plain = _strip_tags_for_compare(text)
        no_text_loss = joined_plain == orig_plain
        no_split_tags = all(validate_bulbul_tags(c).valid for c in chunks)
        results.append({
            "case": name,
            "input_chars": len(text),
            "chunk_count": len(chunks),
            "max_chunk_chars": max_chunk_len,
            "within_500_limit": max_chunk_len <= 500,
            "no_text_loss_or_dup": no_text_loss,
            "no_split_tags": no_split_tags,
            "chunks": chunks,
        })
    return {
        "suite_passed": all(
            r["within_500_limit"] and r["no_text_loss_or_dup"] and r["no_split_tags"]
            for r in results
        ),
        "results": results,
    }
