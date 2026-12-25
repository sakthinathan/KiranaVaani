from typing import Dict, List

# Honest capability matrix verified against live Sarvam APIs on 2026-12-25.
# Only capabilities actually tested are marked True; untested or 400-rejected ones remain False.
LANGUAGE_CAPABILITY_MATRIX: List[Dict[str, object]] = [
    {"code": "hi-IN", "name": "Hindi", "saaras_stt": True, "mayura_translate": True, "sarvam_105b": True, "bulbul_v4_pro": True, "verified_e2e": True, "sku_preservation": True, "verified_pro_voices": ["ishita_hi_ads_informal", "roopa_hi_recovery", "ritu_hi_customer_warm"]},
    {"code": "ta-IN", "name": "Tamil", "saaras_stt": True, "mayura_translate": True, "sarvam_105b": True, "bulbul_v4_pro": True, "verified_e2e": True, "sku_preservation": True, "verified_pro_voices": ["gokul_ta_narration", "aravind_ta_ads"]},
    {"code": "en-IN", "name": "English (India)", "saaras_stt": True, "mayura_translate": True, "sarvam_105b": True, "bulbul_v4_pro": True, "verified_e2e": True, "sku_preservation": True, "verified_pro_voices": ["ishita_enhi_customer_expressive", "shubh_en_ads"]},
    {"code": "bn-IN", "name": "Bengali", "saaras_stt": True, "mayura_translate": True, "sarvam_105b": False, "bulbul_v4_pro": True, "verified_e2e": True, "sku_preservation": True, "verified_pro_voices": ["arnab_bn_conversation"]},
    {"code": "gu-IN", "name": "Gujarati", "saaras_stt": True, "mayura_translate": True, "sarvam_105b": False, "bulbul_v4_pro": True, "verified_e2e": True, "sku_preservation": True, "verified_pro_voices": ["bhavik_gu_conversation"]},
    {"code": "kn-IN", "name": "Kannada", "saaras_stt": True, "mayura_translate": True, "sarvam_105b": False, "bulbul_v4_pro": True, "verified_e2e": True, "sku_preservation": True, "verified_pro_voices": ["chaitra_kn_conversation"]},
    {"code": "mr-IN", "name": "Marathi", "saaras_stt": True, "mayura_translate": True, "sarvam_105b": False, "bulbul_v4_pro": True, "verified_e2e": True, "sku_preservation": True, "verified_pro_voices": ["ishita_mr_conversational"]},
    {"code": "pa-IN", "name": "Punjabi", "saaras_stt": True, "mayura_translate": True, "sarvam_105b": False, "bulbul_v4_pro": True, "verified_e2e": True, "sku_preservation": True, "verified_pro_voices": ["anand_pa_conversation"]},
    {"code": "te-IN", "name": "Telugu", "saaras_stt": True, "mayura_translate": True, "sarvam_105b": False, "bulbul_v4_pro": True, "verified_e2e": True, "sku_preservation": True, "verified_pro_voices": ["kavitha_te_conversation"]},
    {"code": "ml-IN", "name": "Malayalam", "saaras_stt": False, "mayura_translate": True, "sarvam_105b": False, "bulbul_v4_pro": False, "verified_e2e": False, "sku_preservation": True, "verified_pro_voices": []},
    {"code": "od-IN", "name": "Odia", "saaras_stt": False, "mayura_translate": True, "sarvam_105b": False, "bulbul_v4_pro": False, "verified_e2e": False, "sku_preservation": True, "verified_pro_voices": []},
]
