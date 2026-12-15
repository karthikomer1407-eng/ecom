import html
import os
import re
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr

import requests
from flask import current_app


def _environment_flag(name, default=False):
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _send_email(message, order_id, email_type):
    host = os.getenv("SMTP_HOST")
    sender = os.getenv("SMTP_FROM_EMAIL") or os.getenv("SMTP_USERNAME")

    if not host or not sender:
        current_app.logger.warning(
            "SMTP is not configured; %s email for order %s was not sent",
            email_type,
            order_id,
        )
        return False

    port = int(os.getenv("SMTP_PORT", "587"))
    username = os.getenv("SMTP_USERNAME")
    password = os.getenv("SMTP_PASSWORD")
    use_ssl = _environment_flag("SMTP_USE_SSL")
    use_tls = _environment_flag("SMTP_USE_TLS", default=not use_ssl)
    timeout = float(os.getenv("SMTP_TIMEOUT_SECONDS", "15"))

    if bool(username) != bool(password):
        raise ValueError("SMTP_USERNAME and SMTP_PASSWORD must both be configured")
    if use_ssl and use_tls:
        raise ValueError("Enable only one of SMTP_USE_SSL and SMTP_USE_TLS")

    context = ssl.create_default_context()
    if use_ssl:
        with smtplib.SMTP_SSL(host, port, timeout=timeout, context=context) as smtp:
            if username:
                smtp.login(username, password)
            smtp.send_message(message)
    else:
        with smtplib.SMTP(host, port, timeout=timeout) as smtp:
            if use_tls:
                smtp.starttls(context=context)
            if username:
                smtp.login(username, password)
            smtp.send_message(message)

    return True


def send_order_confirmation(order):
    """Send the customer a receipt after online payment or COD order confirmation."""
    sender = os.getenv("SMTP_FROM_EMAIL") or os.getenv("SMTP_USERNAME")
    is_cod = (order.payment_status or "").strip().lower() == "cash on delivery"

    amount = f"INR {order.total_amount:,.2f}"
    item_lines = [
        f"- {item.product_name} x {item.quantity} - "
        f"INR {item.price_at_purchase * item.quantity:,.2f}"
        for item in order.items
    ]
    item_rows = "".join(
        "<tr>"
        f"<td style=\"padding:8px;border-bottom:1px solid #eee\">{html.escape(item.product_name)}</td>"
        f"<td style=\"padding:8px;border-bottom:1px solid #eee;text-align:center\">{item.quantity}</td>"
        f"<td style=\"padding:8px;border-bottom:1px solid #eee;text-align:right\">"
        f"INR {item.price_at_purchase * item.quantity:,.2f}</td>"
        "</tr>"
        for item in order.items
    )
    address = ", ".join(
        part for part in (order.address, order.city, order.postal_code) if part
    )

    lead_text = (
        "Thank you for your order. Your Cash on Delivery order has been confirmed."
        if is_cod
        else "Thank you for your purchase. Your payment has been confirmed."
    )
    amount_label = "Amount due on delivery" if is_cod else "Total paid"
    payment_text_line = (
        "Payment method: Cash on Delivery\n"
        if is_cod
        else f"Payment ID: {order.razorpay_payment_id or 'Confirmed'}\n"
    )

    message = EmailMessage()
    message["Subject"] = (
        f"Your Hayati Elixirs COD order #{order.id} is confirmed"
        if is_cod
        else f"Your Hayati Elixirs order #{order.id} is confirmed"
    )
    message["From"] = formataddr(
        (os.getenv("SMTP_FROM_NAME", "Hayati Elixirs"), sender)
    )
    message["To"] = order.email
    message.set_content(
        f"Hi {order.full_name},\n\n"
        f"{lead_text}\n\n"
        f"Order: #{order.id}\n"
        f"{payment_text_line}"
        f"{amount_label}: {amount}\n\n"
        "Items:\n"
        + "\n".join(item_lines)
        + f"\n\nShipping to: {address}\n\n"
        "You can see your order list and progress on the Track Order page using your checkout email and phone number.\n"
        "We will send another update when your order ships.\n\n"
        "Hayati Elixirs"
    )

    escaped_name = html.escape(order.full_name)
    escaped_address = html.escape(address)
    payment_html_line = (
        "<strong>Payment method:</strong> Cash on Delivery<br>"
        if is_cod
        else f"<strong>Payment ID:</strong> {html.escape(order.razorpay_payment_id or 'Confirmed')}<br>"
    )
    message.add_alternative(
        "<html><body style=\"font-family:Arial,sans-serif;color:#27231d\">"
        f"<p>Hi {escaped_name},</p>"
        f"<p>{html.escape(lead_text)}</p>"
        f"<p><strong>Order:</strong> #{order.id}<br>"
        f"{payment_html_line}"
        f"<strong>{amount_label}:</strong> {amount}</p>"
        "<table style=\"border-collapse:collapse;width:100%;max-width:600px\">"
        "<thead><tr><th style=\"text-align:left;padding:8px\">Item</th>"
        "<th style=\"padding:8px\">Qty</th>"
        "<th style=\"text-align:right;padding:8px\">Amount</th></tr></thead>"
        f"<tbody>{item_rows}</tbody></table>"
        f"<p><strong>Shipping to:</strong> {escaped_address}</p>"
        "<p>You can see your order list and progress on the Track Order page with your checkout email and phone number.</p>"
        "<p>We will send another update when your order ships.</p>"
        "<p>Hayati Elixirs</p></body></html>",
        subtype="html",
    )

    return _send_email(message, order.id, "confirmation")


def send_order_status_update(order, previous_status):
    """Email the customer after an order moves to a new fulfillment status."""
    status_details = {
        "Pending": "Your order is awaiting processing.",
        "Processing": "Your order is being prepared.",
        "Shipped": "Your order has shipped and is on its way.",
        "Delivered": "Your order has been delivered.",
        "Cancelled": "Your order has been cancelled. Please contact us if you need help.",
    }
    status = order.status
    description = status_details.get(status, f"Your order status is now {status}.")
    sender = os.getenv("SMTP_FROM_EMAIL") or os.getenv("SMTP_USERNAME")

    message = EmailMessage()
    message["Subject"] = f"Order #{order.id} update: {status}"
    message["From"] = formataddr(
        (
            os.getenv("SMTP_FROM_NAME", "Hayati Elixirs"),
            sender or "orders@example.com",
        )
    )
    message["To"] = order.email
    message.set_content(
        f"Hi {order.full_name},\n\n"
        f"Your Hayati Elixirs order #{order.id} has been updated.\n"
        f"Previous status: {previous_status}\n"
        f"Current status: {status}\n\n"
        f"{description}\n\n"
        "You can check your order progress on the Track Order page using the contact details from checkout.\n\n"
        "Hayati Elixirs"
    )

    message.add_alternative(
        "<html><body style=\"font-family:Arial,sans-serif;color:#27231d\">"
        f"<p>Hi {html.escape(order.full_name)},</p>"
        f"<p>Your Hayati Elixirs order <strong>#{order.id}</strong> has been updated.</p>"
        "<table style=\"border-collapse:collapse\">"
        f"<tr><td style=\"padding:6px 12px 6px 0\"><strong>Previous status</strong></td>"
        f"<td>{html.escape(previous_status)}</td></tr>"
        f"<tr><td style=\"padding:6px 12px 6px 0\"><strong>Current status</strong></td>"
        f"<td>{html.escape(status)}</td></tr>"
        "</table>"
        f"<p>{html.escape(description)}</p>"
        "<p>You can check your order progress on the Track Order page using the contact details from checkout.</p>"
        "<p>Hayati Elixirs</p></body></html>",
        subtype="html",
    )

    return _send_email(message, order.id, "status update")


def _order_item_lines(order):
    return [
        f"{item.product_name} x {item.quantity}"
        for item in order.items
    ]


def send_admin_new_order_email(order):
    """Email configured admins after an order is successfully placed."""
    recipients = [
        email.strip()
        for email in os.getenv("ADMIN_ORDER_ALERT_EMAILS", "").split(",")
        if email.strip()
    ]
    if not recipients:
        current_app.logger.warning(
            "Admin order email recipients are not configured; order %s was not emailed",
            order.id,
        )
        return False

    amount = f"INR {order.total_amount:,.2f}"
    item_lines = _order_item_lines(order)
    address = ", ".join(
        part for part in (order.address, order.city, order.postal_code) if part
    )
    message = EmailMessage()
    message["Subject"] = f"New {order.payment_status.lower()} order #{order.id}"
    message["From"] = formataddr(
        (
            os.getenv("SMTP_FROM_NAME", "Hayati Elixirs"),
            os.getenv("SMTP_FROM_EMAIL") or os.getenv("SMTP_USERNAME") or "orders@example.com",
        )
    )
    message["To"] = ", ".join(recipients)
    message.set_content(
        f"A new order has been placed.\n\n"
        f"Order: #{order.id}\n"
        f"Payment status: {order.payment_status}\n"
        f"Customer: {order.full_name}\n"
        f"Email: {order.email}\n"
        f"Phone: {order.phone}\n"
        f"Shipping address: {address}\n\n"
        "Items:\n"
        + "\n".join(f"- {item}" for item in item_lines)
        + f"\n\nTotal: {amount}\n"
    )

    item_rows = "".join(
        "<tr>"
        f"<td style=\"padding:8px;border-bottom:1px solid #eee\">{html.escape(item.product_name)}</td>"
        f"<td style=\"padding:8px;border-bottom:1px solid #eee;text-align:center\">{item.quantity}</td>"
        "</tr>"
        for item in order.items
    )
    message.add_alternative(
        "<html><body style=\"font-family:Arial,sans-serif;color:#27231d\">"
        f"<h2>New order #{order.id}</h2>"
        f"<p><strong>Payment status:</strong> {html.escape(order.payment_status)}<br>"
        f"<strong>Customer:</strong> {html.escape(order.full_name)}<br>"
        f"<strong>Email:</strong> {html.escape(order.email)}<br>"
        f"<strong>Phone:</strong> {html.escape(order.phone)}<br>"
        f"<strong>Shipping address:</strong> {html.escape(address)}</p>"
        "<table style=\"border-collapse:collapse;width:100%;max-width:600px\">"
        f"<tbody>{item_rows}</tbody></table>"
        f"<p><strong>Total:</strong> {amount}</p>"
        "</body></html>",
        subtype="html",
    )
    return _send_email(message, order.id, "admin order alert")


def send_admin_new_order_whatsapp(order):
    """Send a WhatsApp template alert to the configured admin number."""
    access_token = os.getenv("WHATSAPP_ACCESS_TOKEN")
    phone_number_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID")
    admin_number = re.sub(
        r"\D", "", os.getenv("ADMIN_ORDER_ALERT_WHATSAPP", "")
    )
    template_name = os.getenv(
        "WHATSAPP_ORDER_TEMPLATE_NAME", "admin_new_order_alert"
    ).strip()
    language = os.getenv("WHATSAPP_ORDER_TEMPLATE_LANGUAGE", "en_US").strip()

    if not all((access_token, phone_number_id, admin_number, template_name, language)):
        current_app.logger.warning(
            "WhatsApp admin alert is not configured; order %s was not sent",
            order.id,
        )
        return False

    items_text = ", ".join(_order_item_lines(order))
    if len(items_text) > 900:
        items_text = items_text[:897].rstrip() + "..."

    api_version = os.getenv("WHATSAPP_API_VERSION", "v27.0").strip().strip("/")
    phone_id = phone_number_id.strip()
    url = f"https://graph.facebook.com/{api_version}/{phone_id}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "to": admin_number,
        "type": "template",
        "template": {
            "name": template_name,
            "language": {"code": language},
            "components": [
                {
                    "type": "body",
                    "parameters": [
                        {"type": "text", "text": f"#{order.id}"},
                        {"type": "text", "text": order.full_name[:200]},
                        {"type": "text", "text": items_text or "Order items"},
                        {"type": "text", "text": f"INR {order.total_amount:,.2f}"},
                    ],
                }
            ],
        },
    }

    response = requests.post(
        url,
        headers={"Authorization": f"Bearer {access_token.strip()}"},
        json=payload,
        timeout=float(os.getenv("WHATSAPP_TIMEOUT_SECONDS", "10")),
    )
    if not response.ok:
        current_app.logger.error(
            "WhatsApp admin alert failed for order %s (HTTP %s)",
            order.id,
            response.status_code,
        )
        return False
    return True


def send_admin_new_order_alerts(order):
    """Attempt both admin channels independently so one failure won't block the other."""
    results = {"email": False, "whatsapp": False}
    try:
        results["email"] = send_admin_new_order_email(order)
    except Exception:  # noqa: BLE001
        current_app.logger.exception(
            "Admin email alert failed for order %s", order.id
        )

    try:
        results["whatsapp"] = send_admin_new_order_whatsapp(order)
    except Exception:  # noqa: BLE001
        current_app.logger.exception(
            "Admin WhatsApp alert failed for order %s", order.id
        )

    return results
