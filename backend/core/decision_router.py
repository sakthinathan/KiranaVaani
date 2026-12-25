from typing import Any, Dict, Optional


def route_decision(
    credit_class: str,
    credit_prob: Optional[float],
    urgency_prob: Optional[float],
    outstanding_balance: float,
    credit_limit: float,
    days_overdue: int,
    is_vip: bool,
    urgent_requested: bool = False,
) -> Dict[str, Any]:
    """
    Deterministic business-rule router on top of Sarvam Prism predictions.
    Never auto-approves or auto-rejects credit based solely on ML probability.
    """
    utilization = (outstanding_balance / credit_limit) if credit_limit > 0 else 1.0
    is_high_credit = credit_class == "high" or utilization >= 0.85 or days_overdue > 15
    is_medium_credit = (not is_high_credit) and (credit_class == "medium" or utilization >= 0.65 or days_overdue > 0)
    is_urgent = urgent_requested or (urgency_prob is not None and urgency_prob >= 0.60)

    requires_human_review = is_high_credit or is_medium_credit

    if is_high_credit:
        return {
            "credit_classification": "high",
            "urgency_classification": "high" if is_urgent else "normal",
            "recommended_strategy": "polite_firm_payment_reminder",
            "recommended_voice": "roopa_hi_recovery",
            "recommended_emotion": None,
            "requires_human_review": True,
            "credit_reason": (
                f"Utilization {round(utilization * 100, 1)}%, {days_overdue} days overdue; "
                f"Prism credit_risk={credit_class}."
            ),
            "urgency_reason": "Priority review needed due to credit exposure." if is_urgent else "Standard urgency.",
        }

    if is_urgent:
        return {
            "credit_classification": "medium" if is_medium_credit else "low",
            "urgency_classification": "high",
            "recommended_strategy": "priority_warehouse_dispatch",
            "recommended_voice": "gokul_ta_narration",
            "recommended_emotion": "<happy>",
            "requires_human_review": is_medium_credit,
            "credit_reason": f"Utilization {round(utilization * 100, 1)}%, {days_overdue} days overdue.",
            "urgency_reason": "Urgent stock requirement flagged for priority warehouse dispatch.",
        }

    if is_vip:
        return {
            "credit_classification": "low",
            "urgency_classification": "normal",
            "recommended_strategy": "vip_festive_promotion",
            "recommended_voice": "ishita_hi_ads_informal",
            "recommended_emotion": "<happy>",
            "requires_human_review": False,
            "credit_reason": f"VIP partner in good standing (utilization {round(utilization * 100, 1)}%).",
            "urgency_reason": "Standard fulfillment timeline.",
        }

    return {
        "credit_classification": "medium" if is_medium_credit else "low",
        "urgency_classification": "normal",
        "recommended_strategy": "friendly_order_confirmation",
        "recommended_voice": "ritu_hi_customer_warm",
        "recommended_emotion": "<happy>",
        "requires_human_review": is_medium_credit,
        "credit_reason": f"Utilization {round(utilization * 100, 1)}%, {days_overdue} days overdue.",
        "urgency_reason": "Standard fulfillment timeline.",
    }


def build_tone_routed_script(
    strategy: str,
    store_name: str,
    language_code: str,
    order_number: Optional[str] = None,
    grand_total: Optional[float] = None,
    outstanding_balance: Optional[float] = None,
) -> Dict[str, str]:
    """Prepare native-script TTS text for Bulbul v4 Pro based on decision strategy."""
    is_tamil = language_code == "ta-IN"

    if strategy == "polite_firm_payment_reminder":
        speaker = "roopa_hi_recovery" if not is_tamil else "gokul_ta_narration"
        bal = round(outstanding_balance or 0.0, 2)
        text = (
            f"வணக்கம் {store_name}, உங்கள் நிலுவைத் தொகை {bal} ரூபாய் விரைவில் செலுத்தவும். நன்றி."
            if is_tamil
            else f"नमस्ते {store_name}, आपका पिछला बकाया {bal} रुपये देय है। कृपया शीघ्र भुगतान करें, धन्यवाद।"
        )
        return {"speaker": speaker, "text": text}

    if strategy == "vip_festive_promotion":
        speaker = "ishita_hi_ads_informal" if not is_tamil else "aravind_ta_ads"
        text = (
            f"<happy>வணக்கம் {store_name}! சிறப்பு தீபாவளி சலுகையில் கூடுதல் தள்ளுபடி உள்ளது.</happy>"
            if is_tamil
            else f"<happy>नमस्ते {store_name}! हमारे वीआईपी फेस्टिव ऑफर में विशेष छूट का लाभ उठाएं।</happy>"
        )
        return {"speaker": speaker, "text": text}

    speaker = "gokul_ta_narration" if is_tamil else "ritu_hi_customer_warm"
    ord_ref = order_number or "N/A"
    amt = round(grand_total or 0.0, 2)
    text = (
        f"<happy>வணக்கம் {store_name}! உங்கள் ஆர்டர் {ord_ref} (மொத்தம் {amt} ரூபாய்) உறுதி செய்யப்பட்டது.</happy>"
        if is_tamil
        else f"<happy>नमस्ते {store_name}! आपका ऑर्डर {ord_ref} (कुल {amt} रुपये) कन्फर्म हो गया है।</happy>"
    )
    return {"speaker": speaker, "text": text}
