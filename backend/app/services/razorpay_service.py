import razorpay

from app.config import (
        RAZORPAY_KEY_ID,
        RAZORPAY_KEY_SECRET,
    )


client = razorpay.Client(
        auth=(
            RAZORPAY_KEY_ID,
            RAZORPAY_KEY_SECRET,
        )
    )


def create_order(amount: int, currency: str = "INR"):
        order = client.order.create({
            "amount": amount,
            "currency": currency,
            "payment_capture": 1,
        })

        return order