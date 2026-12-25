from typing import Dict, List
from backend.utils.error_handler import SarvamServiceError

# Live-verified bulbul:v4-pro voices (tested 2026-12-25 against api.sarvam.ai/text-to-speech)
# Note: nila_ta_customer, thenmozhi_ta_customer, and ml-IN/od-IN voices returned HTTP 400 on bulbul:v4-pro and are excluded.
VERIFIED_PRO_VOICES: List[Dict[str, str]] = [
    {"id": "ishita_hi_ads_informal", "label": "Ishita (Hindi Ads Informal)", "language": "hi-IN", "role": "Promotions & Festive"},
    {"id": "roopa_hi_recovery", "label": "Roopa (Hindi Recovery)", "language": "hi-IN", "role": "Payment Reminders"},
    {"id": "ritu_hi_customer_warm", "label": "Ritu (Hindi Customer Warm)", "language": "hi-IN", "role": "Order Confirmation"},
    {"id": "gokul_ta_narration", "label": "Gokul (Tamil Narration)", "language": "ta-IN", "role": "Tamil Order & Alerts"},
    {"id": "aravind_ta_ads", "label": "Aravind (Tamil Ads)", "language": "ta-IN", "role": "Tamil Promotions"},
    {"id": "ishita_enhi_customer_expressive", "label": "Ishita (En-Hi Expressive)", "language": "en-IN", "role": "Bilingual Kirana"},
    {"id": "shubh_en_ads", "label": "Shubh (English Ads)", "language": "en-IN", "role": "English Broadcast"},
    {"id": "arnab_bn_conversation", "label": "Arnab (Bengali Conversation)", "language": "bn-IN", "role": "Bengali Orders"},
    {"id": "bhavik_gu_conversation", "label": "Bhavik (Gujarati Conversation)", "language": "gu-IN", "role": "Gujarati Orders"},
    {"id": "chaitra_kn_conversation", "label": "Chaitra (Kannada Conversation)", "language": "kn-IN", "role": "Kannada Orders"},
    {"id": "ishita_mr_conversational", "label": "Ishita (Marathi Conversational)", "language": "mr-IN", "role": "Marathi Orders"},
    {"id": "anand_pa_conversation", "label": "Anand (Punjabi Conversation)", "language": "pa-IN", "role": "Punjabi Orders"},
    {"id": "kavitha_te_conversation", "label": "Kavitha (Telugu Conversation)", "language": "te-IN", "role": "Telugu Orders"},
]

_VOICE_MAP: Dict[str, Dict[str, str]] = {v["id"]: v for v in VERIFIED_PRO_VOICES}


def is_voice_compatible(speaker: str, language_code: str) -> bool:
    meta = _VOICE_MAP.get(speaker)
    if not meta:
        return False
    if meta["language"] == language_code:
        return True
    # En-Hi bilingual expressive voice supports both en-IN and hi-IN
    if speaker == "ishita_enhi_customer_expressive" and language_code in ("en-IN", "hi-IN"):
        return True
    return False


def validate_pro_voice_language(speaker: str, language_code: str) -> None:
    if speaker not in _VOICE_MAP:
        raise SarvamServiceError(
            message=f"Speaker '{speaker}' is not a verified bulbul:v4-pro voice. "
            f"Verified Pro voices: {', '.join(sorted(_VOICE_MAP.keys()))}.",
            status_code=422,
            service="bulbul",
        )
    if not is_voice_compatible(speaker, language_code):
        expected_lang = _VOICE_MAP[speaker]["language"]
        raise SarvamServiceError(
            message=f"Speaker '{speaker}' ({expected_lang}) is not compatible with language '{language_code}'.",
            status_code=422,
            service="bulbul",
        )
