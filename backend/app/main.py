import os
import hmac
import hashlib
from pathlib import Path
from datetime import datetime

from fastapi import FastAPI, Request, Header, HTTPException, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.database import Base, engine, SessionLocal
from app.models.recovery import RecoveryCase

from app.services.razorpay_service import create_order

from app.services.recovery_service import (
    create_recovery_case,
    retry_payment,
    send_customer_message,
    mark_case_recovered,
)

from app.services.ai_service import analyze_payment_failure


# =========================================================
# PATHS
# =========================================================

APP_DIR = Path(__file__).resolve().parent
BACKEND_DIR = APP_DIR.parent
PROJECT_DIR = BACKEND_DIR.parent

FRONTEND_DIR = PROJECT_DIR / "frontend"
INDEX_FILE = FRONTEND_DIR / "index.html"


# =========================================================
# APPLICATION
# =========================================================

app = FastAPI(
    title="RecoverIQ",
    description="AI Revenue Recovery Agent",
    version="1.0.0",
)


# =========================================================
# DATABASE
# =========================================================

Base.metadata.create_all(bind=engine)


# =========================================================
# CORS
# =========================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================================================
# REQUEST MODELS
# =========================================================

class OrderRequest(BaseModel):
    amount: int
    currency: str = "INR"


# =========================================================
# BASIC ROUTES
# =========================================================

@app.get("/")
def root():
    return {
        "project": "RecoverIQ",
        "status": "running",
        "mode": "razorpay_test",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
    }


# =========================================================
# FRONTEND
# =========================================================

def frontend_file():
    """
    Return frontend/index.html using an absolute path.
    """

    if not INDEX_FILE.exists():
        raise HTTPException(
            status_code=500,
            detail=f"Frontend file not found: {INDEX_FILE}",
        )

    return FileResponse(
        path=str(INDEX_FILE),
        media_type="text/html",
    )


@app.get("/dashboard")
def dashboard():
    return frontend_file()


@app.get("/app")
def app_page():
    return frontend_file()


# =========================================================
# RAZORPAY ORDER CREATION
# =========================================================

@app.post("/orders")
def create_razorpay_order(
    request: OrderRequest,
):
    try:

        order = create_order(
            amount=request.amount,
            currency=request.currency,
        )

        return {
            "success": True,
            "order": order,
        }

    except Exception as e:

        print()
        print("--------------------------------")
        print("ORDER CREATION ERROR")
        print("--------------------------------")
        print(str(e))

        raise HTTPException(
            status_code=500,
            detail="Failed to create Razorpay order",
        )


# =========================================================
# RAZORPAY WEBHOOK
# =========================================================

@app.post("/webhooks/razorpay")
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: str = Header(default=None),
):

    # -----------------------------------------------------
    # 1. Read RAW request body
    # -----------------------------------------------------

    body = await request.body()


    # -----------------------------------------------------
    # 2. Get webhook secret
    # -----------------------------------------------------

    webhook_secret = os.getenv(
        "RAZORPAY_WEBHOOK_SECRET"
    )

    if not webhook_secret:

        raise HTTPException(
            status_code=500,
            detail="RAZORPAY_WEBHOOK_SECRET is not configured",
        )


    # -----------------------------------------------------
    # 3. Generate expected signature
    # -----------------------------------------------------

    expected_signature = hmac.new(
        webhook_secret.encode("utf-8"),
        body,
        hashlib.sha256,
    ).hexdigest()


    # -----------------------------------------------------
    # 4. Verify signature
    # -----------------------------------------------------

    if not hmac.compare_digest(
        expected_signature,
        x_razorpay_signature or "",
    ):

        print("INVALID RAZORPAY WEBHOOK SIGNATURE")

        raise HTTPException(
            status_code=400,
            detail="Invalid webhook signature",
        )


    # -----------------------------------------------------
    # 5. Parse JSON
    # -----------------------------------------------------

    try:

        payload = await request.json()

    except Exception:

        raise HTTPException(
            status_code=400,
            detail="Invalid JSON payload",
        )


    event = payload.get("event")


    # =====================================================
    # WEBHOOK LOG
    # =====================================================

    print()
    print("================================")
    print("RAZORPAY WEBHOOK RECEIVED")
    print("================================")
    print("Event:", event)


    # =====================================================
    # PAYMENT FAILED
    # =====================================================

    if event == "payment.failed":

        payment = (
            payload
            .get("payload", {})
            .get("payment", {})
            .get("entity", {})
        )


        payment_id = payment.get("id")


        print("Payment ID:", payment_id)
        print("Order ID:", payment.get("order_id"))
        print("Amount:", payment.get("amount"))
        print("Currency:", payment.get("currency"))
        print("Method:", payment.get("method"))
        print("Error Code:", payment.get("error_code"))
        print(
            "Error Description:",
            payment.get("error_description"),
        )
        print(
            "Error Reason:",
            payment.get("error_reason"),
        )


        # -------------------------------------------------
        # DATABASE
        # -------------------------------------------------

        db = SessionLocal()

        try:

            # =================================================
            # DUPLICATE WEBHOOK PROTECTION
            # =================================================
            #
            # Razorpay can send the same webhook more than once.
            #
            # IMPORTANT:
            # Check the database BEFORE running Gemini.
            # This prevents duplicate AI calls.
            # =================================================

            if payment_id:

                existing_case = (
                    db.query(RecoveryCase)
                    .filter(
                        RecoveryCase.payment_id == payment_id
                    )
                    .first()
                )


                if existing_case:

                    print()
                    print("--------------------------------")
                    print("DUPLICATE PAYMENT WEBHOOK")
                    print("--------------------------------")
                    print(
                        "Payment ID:",
                        payment_id,
                    )
                    print(
                        "Existing Case:",
                        existing_case.case_id,
                    )
                    print(
                        "AI analysis skipped."
                    )


                    return {
                        "status": "already_processed",
                        "event": event,
                        "payment_id": payment_id,
                        "case_id": existing_case.case_id,
                    }


            # -------------------------------------------------
            # AI ANALYSIS
            # -------------------------------------------------

            analysis = analyze_payment_failure(
                payment
            )


            # -------------------------------------------------
            # Print AI analysis
            # -------------------------------------------------

            print()
            print("--------------------------------")
            print("AI RECOVERY ANALYSIS")
            print("--------------------------------")

            print(
                "Failure Type:",
                analysis.get("failure_type"),
            )

            print(
                "Diagnosis:",
                analysis.get("diagnosis"),
            )

            print(
                "Payment Method:",
                analysis.get("payment_method"),
            )

            probability = analysis.get(
                "recovery_probability"
            )

            if probability is not None:

                print(
                    "Recovery Probability:",
                    f"{probability * 100:.0f}%",
                )

            print(
                "AI Priority:",
                analysis.get("priority"),
            )

            print(
                "Recommended Action:",
                analysis.get("recommended_action"),
            )

            print(
                "Retry After:",
                f'{analysis.get("retry_after_minutes")} minutes',
            )

            print("Recovery Strategy:")

            print(
                analysis.get("recovery_strategy")
            )

            print("Customer Message:")

            print(
                analysis.get("customer_message")
            )


            # -------------------------------------------------
            # CREATE RECOVERY CASE
            # -------------------------------------------------

            recovery_case = create_recovery_case(
                db=db,
                payment=payment,
                analysis=analysis,
            )


            # -------------------------------------------------
            # Print case
            # -------------------------------------------------

            print()
            print("--------------------------------")
            print("RECOVERY CASE CREATED")
            print("--------------------------------")

            print(
                "Case ID:",
                recovery_case.case_id,
            )

            print(
                "Status:",
                recovery_case.status,
            )

            print(
                "Priority:",
                recovery_case.priority,
            )

            print(
                "Recommended Action:",
                recovery_case.recommended_action,
            )

            if (
                recovery_case.recovery_probability
                is not None
            ):

                print(
                    "Recovery Probability:",
                    f"{recovery_case.recovery_probability * 100:.0f}%",
                )


        except Exception as e:

            db.rollback()

            print()
            print("--------------------------------")
            print("RECOVERY PROCESSING ERROR")
            print("--------------------------------")
            print(str(e))

            raise HTTPException(
                status_code=500,
                detail="Failed to process payment failure",
            )

        finally:

            db.close()


    # =====================================================
    # OTHER EVENTS
    # =====================================================

    else:

        print(
            "Webhook event received but not handled:",
            event,
        )


    return {
        "status": "received",
        "event": event,
    }


# =========================================================
# GET ALL RECOVERY CASES
# =========================================================

@app.get("/recovery-cases")
def get_recovery_cases():

    db = SessionLocal()

    try:

        cases = (
            db.query(RecoveryCase)
            .order_by(
                RecoveryCase.created_at.desc()
            )
            .all()
        )


        return {
            "success": True,
            "count": len(cases),

            "cases": [

                {
                    "id": case.id,
                    "case_id": case.case_id,

                    "payment_id": case.payment_id,
                    "order_id": case.order_id,

                    "amount": case.amount,
                    "currency": case.currency,

                    "payment_method":
                        case.payment_method,

                    "failure_code":
                        case.failure_code,

                    "failure_reason":
                        case.failure_reason,

                    "failure_description":
                        case.failure_description,

                    "failure_type":
                        case.failure_type,

                    "diagnosis":
                        case.diagnosis,

                    "recovery_probability":
                        case.recovery_probability,

                    "priority":
                        case.priority,

                    "recommended_action":
                        case.recommended_action,

                    "retry_after_minutes":
                        case.retry_after_minutes,

                    "recovery_strategy":
                        case.recovery_strategy,

                    "customer_message":
                        case.customer_message,

                    "status":
                        case.status,

                    "created_at":
                        (
                            case.created_at.isoformat()
                            if case.created_at
                            else None
                        ),

                    "recovered_at":
                        (
                            case.recovered_at.isoformat()
                            if case.recovered_at
                            else None
                        ),
                }

                for case in cases

            ],
        }


    except Exception as e:

        print()
        print("--------------------------------")
        print("GET RECOVERY CASES ERROR")
        print("--------------------------------")
        print(str(e))

        raise HTTPException(
            status_code=500,
            detail="Failed to load recovery cases",
        )


    finally:

        db.close()


# =========================================================
# API ALIAS FOR RECOVERY CASES
# =========================================================

@app.get("/api/recovery-cases")
def api_get_recovery_cases():

    return get_recovery_cases()


# =========================================================
# GET SINGLE RECOVERY CASE
# =========================================================

@app.get("/recovery-cases/{case_id}")
def get_recovery_case(
    case_id: str,
):

    db = SessionLocal()

    try:

        case = (
            db.query(RecoveryCase)
            .filter(
                RecoveryCase.case_id == case_id
            )
            .first()
        )


        if not case:

            raise HTTPException(
                status_code=404,
                detail="Recovery case not found",
            )


        return {
            "success": True,

            "case": {

                "id": case.id,
                "case_id": case.case_id,

                "payment_id":
                    case.payment_id,

                "order_id":
                    case.order_id,

                "amount":
                    case.amount,

                "currency":
                    case.currency,

                "payment_method":
                    case.payment_method,

                "failure_code":
                    case.failure_code,

                "failure_reason":
                    case.failure_reason,

                "failure_description":
                    case.failure_description,

                "failure_type":
                    case.failure_type,

                "diagnosis":
                    case.diagnosis,

                "recovery_probability":
                    case.recovery_probability,

                "priority":
                    case.priority,

                "recommended_action":
                    case.recommended_action,

                "retry_after_minutes":
                    case.retry_after_minutes,

                "recovery_strategy":
                    case.recovery_strategy,

                "customer_message":
                    case.customer_message,

                "status":
                    case.status,

                "created_at":
                    (
                        case.created_at.isoformat()
                        if case.created_at
                        else None
                    ),

                "recovered_at":
                    (
                        case.recovered_at.isoformat()
                        if case.recovered_at
                        else None
                    ),
            },
        }


    finally:

        db.close()


# =========================================================
# RETRY PAYMENT
# =========================================================

@app.post("/recovery-cases/{case_id}/retry")
def retry_recovery_payment(
    case_id: str,
):

    db = SessionLocal()

    try:

        result = retry_payment(
            db=db,
            case_id=case_id,
        )

        return result


    except ValueError as e:

        raise HTTPException(
            status_code=404,
            detail=str(e),
        )


    except Exception as e:

        db.rollback()

        print()
        print("--------------------------------")
        print("RETRY PAYMENT ERROR")
        print("--------------------------------")
        print(str(e))

        raise HTTPException(
            status_code=500,
            detail="Failed to create retry payment",
        )


    finally:

        db.close()


# =========================================================
# SEND CUSTOMER MESSAGE
# =========================================================

@app.post("/recovery-cases/{case_id}/message")
def send_recovery_message(
    case_id: str,
):

    db = SessionLocal()

    try:

        result = send_customer_message(
            db=db,
            case_id=case_id,
        )

        return result


    except ValueError as e:

        raise HTTPException(
            status_code=404,
            detail=str(e),
        )


    except Exception as e:

        print()
        print("--------------------------------")
        print("MESSAGE ERROR")
        print("--------------------------------")
        print(str(e))

        raise HTTPException(
            status_code=500,
            detail="Failed to send customer message",
        )


    finally:

        db.close()


# =========================================================
# MARK CASE AS RECOVERED
# =========================================================

@app.post("/recovery-cases/{case_id}/recover")
def recover_case(
    case_id: str,
):

    db = SessionLocal()

    try:

        case = mark_case_recovered(
            db=db,
            case_id=case_id,
        )

        return {
            "success": True,
            "case_id": case.case_id,
            "status": case.status,

            "recovered_at":
                (
                    case.recovered_at.isoformat()
                    if case.recovered_at
                    else None
                ),
        }


    except ValueError as e:

        raise HTTPException(
            status_code=404,
            detail=str(e),
        )


    except Exception as e:

        db.rollback()

        print()
        print("--------------------------------")
        print("RECOVER CASE ERROR")
        print("--------------------------------")
        print(str(e))

        raise HTTPException(
            status_code=500,
            detail="Failed to mark case as recovered",
        )


    finally:

        db.close()


# =========================================================
# DASHBOARD STATS
# =========================================================

@app.get("/dashboard/stats")
def get_dashboard_stats():

    db = SessionLocal()

    try:

        cases = (
            db.query(RecoveryCase)
            .all()
        )


        # -------------------------------------------------
        # Total failed payments
        # -------------------------------------------------

        total_failed_payments = len(cases)


        # -------------------------------------------------
        # Revenue at risk
        # -------------------------------------------------

        # Razorpay amounts are stored in paise.
        # Dashboard values are returned in rupees.

        total_revenue_at_risk = sum(
            case.amount or 0
            for case in cases
            if case.status != "recovered"
        ) / 100


        # -------------------------------------------------
        # High priority cases
        # -------------------------------------------------

        high_priority_cases = sum(
            1
            for case in cases
            if case.priority == "high"
            and case.status != "recovered"
        )


        # -------------------------------------------------
        # Estimated recoverable
        # -------------------------------------------------

        # Convert paise to rupees after
        # applying recovery probability.

        estimated_recoverable = sum(
            (case.amount or 0)
            * (case.recovery_probability or 0)
            for case in cases
            if case.status != "recovered"
        ) / 100


        # -------------------------------------------------
        # Open cases
        # -------------------------------------------------

        open_cases = sum(
            1
            for case in cases
            if case.status == "open"
        )


        # -------------------------------------------------
        # Recovered cases
        # -------------------------------------------------

        recovered_cases = sum(
            1
            for case in cases
            if case.status == "recovered"
        )


        return {

            "success": True,

            "total_failed_payments":
                total_failed_payments,

            "total_revenue_at_risk":
                total_revenue_at_risk,

            "high_priority_cases":
                high_priority_cases,

            "estimated_recoverable":
                round(estimated_recoverable),

            "open_cases":
                open_cases,

            "recovered_cases":
                recovered_cases,
        }


    except Exception as e:

        print()
        print("--------------------------------")
        print("DASHBOARD STATS ERROR")
        print("--------------------------------")
        print(str(e))

        raise HTTPException(
            status_code=500,
            detail="Failed to load dashboard stats",
        )


    finally:

        db.close()


# =========================================================
# API ALIAS FOR DASHBOARD STATS
# =========================================================

@app.get("/api/dashboard/stats")
def api_dashboard_stats():

    return get_dashboard_stats()


# =========================================================
# MARKET API
# =========================================================

@app.get("/api/market/status")
def market_status():

    return {
        "success": True,
        "status": "unavailable",
        "message": "Market data service is not configured.",
    }


@app.get("/api/market/indices")
def market_indices():

    return {
        "success": True,
        "indices": [],
        "message": "Market data service is not configured.",
    }


@app.get("/api/news")
def market_news(
    symbol: str = "",
    limit: int = 50,
):

    return {
        "success": True,
        "symbol": symbol,
        "limit": limit,
        "news": [],
        "message": "News service is not configured.",
    }


# =========================================================
# WEBSOCKET
# =========================================================

@app.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket,
):

    await websocket.accept()

    try:

        symbols = websocket.query_params.get(
            "symbols",
            "",
        )

        requested_symbols = [
            symbol.strip()
            for symbol in symbols.split(",")
            if symbol.strip()
        ]


        await websocket.send_json(
            {
                "type": "status",
                "success": True,
                "symbols": requested_symbols,
                "message": (
                    "Market WebSocket connected. "
                    "Live market provider is not configured."
                ),
            }
        )


        while True:

            message = await websocket.receive_text()


            await websocket.send_json(
                {
                    "type": "status",
                    "success": True,
                    "message": (
                        "Market data provider "
                        "is not configured."
                    ),
                }
            )


    except Exception:

        try:

            await websocket.close()

        except Exception:

            pass