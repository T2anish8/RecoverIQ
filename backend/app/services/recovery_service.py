from datetime import datetime

from sqlalchemy.orm import Session

from app.models.recovery import RecoveryCase
from app.services.razorpay_service import create_order


def create_recovery_case(
    db: Session,
    payment: dict,
    analysis: dict | None = None,
) -> RecoveryCase:

    payment_id = payment.get("id")
    order_id = payment.get("order_id")

    # -----------------------------------------------------
    # Prevent duplicate cases
    # -----------------------------------------------------

    existing_case = (
        db.query(RecoveryCase)
        .filter(
            RecoveryCase.payment_id == payment_id
        )
        .first()
    )

    if existing_case:
        return existing_case

    # -----------------------------------------------------
    # Generate case ID
    # -----------------------------------------------------

    case_id = (
        f"REC-{datetime.utcnow().strftime('%Y%m%d%H%M%S%f')}"
    )

    # -----------------------------------------------------
    # Create base recovery case
    # -----------------------------------------------------

    case = RecoveryCase(
        case_id=case_id,
        payment_id=payment_id,
        order_id=order_id,
        amount=payment.get("amount", 0),
        currency=payment.get("currency", "INR"),
        payment_method=payment.get("method"),
        failure_code=payment.get("error_code"),
        failure_reason=payment.get("error_reason"),
        failure_description=payment.get(
            "error_description"
        ),
        status="open",
        priority="medium",
    )

    # -----------------------------------------------------
    # Store AI analysis
    # -----------------------------------------------------

    if analysis:

        case.failure_type = analysis.get(
            "failure_type"
        )

        case.diagnosis = analysis.get(
            "diagnosis"
        )

        case.recovery_probability = analysis.get(
            "recovery_probability"
        )

        case.priority = analysis.get(
            "priority",
            "medium",
        )

        case.recommended_action = analysis.get(
            "recommended_action"
        )

        case.retry_after_minutes = analysis.get(
            "retry_after_minutes"
        )

        case.recovery_strategy = analysis.get(
            "recovery_strategy"
        )

        case.customer_message = analysis.get(
            "customer_message"
        )

    # -----------------------------------------------------
    # Save
    # -----------------------------------------------------

    db.add(case)
    db.commit()
    db.refresh(case)

    return case


# =========================================================
# RETRY PAYMENT
# =========================================================

def retry_payment(
    db: Session,
    case_id: str,
):

    case = (
        db.query(RecoveryCase)
        .filter(
            RecoveryCase.case_id == case_id
        )
        .first()
    )

    if not case:
        raise ValueError(
            "Recovery case not found"
        )

    if case.status == "recovered":
        raise ValueError(
            "This payment has already been recovered"
        )

    # Create a NEW Razorpay order.
    #
    # amount is already stored in paise.
    #

    order = create_order(
        amount=case.amount,
        currency=case.currency or "INR",
    )

    return {
        "success": True,
        "case_id": case.case_id,
        "order": order,
        "customer_message": case.customer_message,
    }


# =========================================================
# SEND CUSTOMER MESSAGE
# =========================================================

def send_customer_message(
    db: Session,
    case_id: str,
):

    case = (
        db.query(RecoveryCase)
        .filter(
            RecoveryCase.case_id == case_id
        )
        .first()
    )

    if not case:
        raise ValueError(
            "Recovery case not found"
        )

    if not case.customer_message:
        raise ValueError(
            "No customer message is available"
        )

    # For now this is a DEMO action.
    #
    # We return the AI-generated message.
    #
    # Later this can be connected to:
    # - Email
    # - SMS
    # - WhatsApp
    #

    return {
        "success": True,
        "case_id": case.case_id,
        "message": case.customer_message,
    }


# =========================================================
# MARK CASE AS RECOVERED
# =========================================================

def mark_case_recovered(
    db: Session,
    case_id: str,
):

    case = (
        db.query(RecoveryCase)
        .filter(
            RecoveryCase.case_id == case_id
        )
        .first()
    )

    if not case:
        raise ValueError(
            "Recovery case not found"
        )

    if case.status == "recovered":
        return case

    case.status = "recovered"
    case.recovered_at = datetime.utcnow()

    db.commit()
    db.refresh(case)

    return case