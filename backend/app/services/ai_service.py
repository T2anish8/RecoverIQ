import json
import os
from typing import Dict, Any

from dotenv import load_dotenv

load_dotenv()


# =========================================================
# CONFIGURATION
# =========================================================

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY")


# =========================================================
# AI ANALYSIS
# =========================================================

def analyze_payment_failure(
    payment: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Analyze a failed Razorpay payment.

    Primary:
        Google Gemini

    Fallback:
        Local rule-based classifier

    This guarantees that the recovery system continues
    working even when the AI provider is unavailable.
    """

    if GOOGLE_API_KEY:

        try:

            result = analyze_with_gemini(
                payment
            )

            if result:

                return result

        except Exception as e:

            print()
            print("--------------------------------")
            print("GEMINI AI ERROR")
            print("--------------------------------")
            print(str(e))
            print("Falling back to rule-based analysis...")


    # -----------------------------------------------------
    # SAFE FALLBACK
    # -----------------------------------------------------

    return analyze_with_rules(
        payment
    )


# =========================================================
# GEMINI ANALYSIS
# =========================================================

def analyze_with_gemini(
    payment: Dict[str, Any]
) -> Dict[str, Any]:

    from google import genai


    client = genai.Client(
        api_key=GOOGLE_API_KEY
    )


    error_code = (
        payment.get("error_code")
        or ""
    )

    error_reason = (
        payment.get("error_reason")
        or ""
    )

    error_description = (
        payment.get("error_description")
        or ""
    )

    method = (
        payment.get("method")
        or "unknown"
    )

    amount = (
        payment.get("amount")
        or 0
    )


    prompt = f"""
You are an AI payment recovery analyst.

Analyze this failed Razorpay payment.

Payment information:

Amount in paise:
{amount}

Payment method:
{method}

Error code:
{error_code}

Error reason:
{error_reason}

Error description:
{error_description}

Return ONLY valid JSON.

Use exactly this structure:

{{
    "failure_type": "string",
    "diagnosis": "string",
    "payment_method": "string",
    "amount": {amount},
    "error_code": "{error_code}",
    "error_reason": "{error_reason}",
    "recovery_probability": 0.0,
    "priority": "high",
    "recommended_action": "retry_payment",
    "retry_after_minutes": 15,
    "recovery_strategy": "string",
    "customer_message": "string"
}}

Rules:

recovery_probability must be between 0.0 and 1.0.

priority must be one of:
high
medium
low

recommended_action should preferably be one of:
retry_payment
offer_alternative_payment
send_payment_link

Be concise and practical.
"""


    response = client.models.generate_content(
        model="gemini-2.5-flash",
        contents=prompt,
    )


    text = (
        response.text
        if response and response.text
        else ""
    )


    if not text:

        raise ValueError(
            "Gemini returned an empty response."
        )


    # -----------------------------------------------------
    # Remove markdown JSON fences if Gemini adds them.
    # -----------------------------------------------------

    text = text.strip()


    if text.startswith("```json"):

        text = text[7:]


    elif text.startswith("```"):

        text = text[3:]


    if text.endswith("```"):

        text = text[:-3]


    text = text.strip()


    result = json.loads(
        text
    )


    # -----------------------------------------------------
    # Validate required fields.
    # -----------------------------------------------------

    required_fields = [
        "failure_type",
        "diagnosis",
        "payment_method",
        "recovery_probability",
        "priority",
        "recommended_action",
        "retry_after_minutes",
        "recovery_strategy",
        "customer_message",
    ]


    for field in required_fields:

        if field not in result:

            raise ValueError(
                f"Gemini response missing field: {field}"
            )


    # -----------------------------------------------------
    # Normalize probability.
    # -----------------------------------------------------

    probability = float(
        result["recovery_probability"]
    )


    if probability > 1:

        probability = probability / 100


    probability = max(
        0.0,
        min(1.0, probability)
    )


    result["recovery_probability"] = (
        probability
    )


    # -----------------------------------------------------
    # Ensure original payment metadata remains intact.
    # -----------------------------------------------------

    result["payment_method"] = method

    result["amount"] = amount

    result["error_code"] = error_code

    result["error_reason"] = error_reason


    return result


# =========================================================
# RULE-BASED FALLBACK
# =========================================================

def analyze_with_rules(
    payment: Dict[str, Any]
) -> Dict[str, Any]:

    """
    Existing deterministic recovery engine.

    Used whenever Gemini is unavailable or fails.
    """

    error_code = (
        payment.get("error_code")
        or ""
    )

    error_reason = (
        payment.get("error_reason")
        or ""
    )

    error_description = (
        payment.get("error_description")
        or ""
    )

    method = (
        payment.get("method")
        or "unknown"
    )

    amount = (
        payment.get("amount")
        or 0
    )


    reason = (
        error_reason.lower()
    )

    description = (
        error_description.lower()
    )

    combined_text = (
        f"{reason} {description}"
    )


    # =====================================================
    # CUSTOMER CANCELLED
    # =====================================================

    if (
        "cancel" in combined_text
        or "cancelled" in combined_text
    ):

        failure_type = (
            "customer_cancelled"
        )

        diagnosis = (
            "The customer started the payment "
            "but did not complete the transaction."
        )

        recovery_probability = 0.78

        recommended_action = (
            "retry_payment"
        )

        retry_after_minutes = 15


    # =====================================================
    # INSUFFICIENT FUNDS
    # =====================================================

    elif (
        "insufficient" in combined_text
        or "fund" in combined_text
    ):

        failure_type = (
            "insufficient_funds"
        )

        diagnosis = (
            "The payment could not be completed "
            "because sufficient funds were unavailable."
        )

        recovery_probability = 0.52

        recommended_action = (
            "offer_alternative_payment"
        )

        retry_after_minutes = 60


    # =====================================================
    # TECHNICAL FAILURE
    # =====================================================

    elif (
        "timeout" in combined_text
        or "network" in combined_text
        or "temporary" in combined_text
    ):

        failure_type = (
            "technical_failure"
        )

        diagnosis = (
            "The payment appears to have failed "
            "because of a temporary technical issue."
        )

        recovery_probability = 0.72

        recommended_action = (
            "retry_payment"
        )

        retry_after_minutes = 10


    # =====================================================
    # AUTHENTICATION FAILURE
    # =====================================================

    elif (
        "authentication" in combined_text
        or "auth" in combined_text
        or "otp" in combined_text
    ):

        failure_type = (
            "authentication_failure"
        )

        diagnosis = (
            "The payment authentication step "
            "was not completed successfully."
        )

        recovery_probability = 0.61

        recommended_action = (
            "retry_payment"
        )

        retry_after_minutes = 30


    # =====================================================
    # PAYMENT DECLINED
    # =====================================================

    elif (
        "declin" in combined_text
        or "card" in combined_text
    ):

        failure_type = (
            "payment_declined"
        )

        diagnosis = (
            "The payment method was declined. "
            "An alternative payment method may improve "
            "the chance of successful recovery."
        )

        recovery_probability = 0.55

        recommended_action = (
            "offer_alternative_payment"
        )

        retry_after_minutes = 30


    # =====================================================
    # UNKNOWN
    # =====================================================

    else:

        failure_type = (
            "unknown"
        )

        diagnosis = (
            "The payment failed but the available "
            "failure information does not identify "
            "a specific cause."
        )

        recovery_probability = 0.45

        recommended_action = (
            "send_payment_link"
        )

        retry_after_minutes = 30


    # =====================================================
    # PRIORITY
    # =====================================================

    if recovery_probability >= 0.70:

        priority = "high"

    elif recovery_probability >= 0.50:

        priority = "medium"

    else:

        priority = "low"


    # =====================================================
    # RECOVERY STRATEGY
    # =====================================================

    if (
        recommended_action
        == "retry_payment"
    ):

        recovery_strategy = (
            f"Retry the payment after "
            f"{retry_after_minutes} minutes."
        )


    elif (
        recommended_action
        == "offer_alternative_payment"
    ):

        recovery_strategy = (
            "Offer the customer an alternative "
            "payment method."
        )


    else:

        recovery_strategy = (
            "Generate a secure payment link and "
            "send it to the customer."
        )


    # =====================================================
    # CUSTOMER MESSAGE
    # =====================================================

    if (
        recommended_action
        == "retry_payment"
    ):

        customer_message = (
            "Your payment wasn't completed. "
            "Your order is still active. "
            "Please try the payment again to continue."
        )


    elif (
        recommended_action
        == "offer_alternative_payment"
    ):

        customer_message = (
            "Your payment could not be completed. "
            "Please try another payment method "
            "to complete your order."
        )


    else:

        customer_message = (
            "Your payment could not be completed. "
            "Your order is still active. "
            "Please use the secure payment link "
            "to try again."
        )


    # =====================================================
    # RETURN
    # =====================================================

    return {

        "failure_type":
            failure_type,

        "diagnosis":
            diagnosis,

        "payment_method":
            method,

        "amount":
            amount,

        "error_code":
            error_code,

        "error_reason":
            error_reason,

        "recovery_probability":
            recovery_probability,

        "priority":
            priority,

        "recommended_action":
            recommended_action,

        "retry_after_minutes":
            retry_after_minutes,

        "recovery_strategy":
            recovery_strategy,

        "customer_message":
            customer_message,
    }