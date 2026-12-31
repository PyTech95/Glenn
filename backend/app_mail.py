"""Emails sent for the mobile app: sign-in codes, orders and theft alerts.

Two ways to send, checked in this order:
  1. Your own mail server: set SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD and SMTP_FROM.
  2. The email service the website already uses for new enquiries (EMERGENT_EMAIL_KEY).
With neither, nothing is sent and the app says that email is not available.
"""
import asyncio
import logging
import os
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formataddr
from html import escape

import httpx

from email_guard import _assert_safe_email

EMAIL_BASE_URL = 'https://integrations.emergentagent.com'
log = logging.getLogger('glenntek.app.mail')


def mail_configured():
    return bool(os.environ.get('SMTP_HOST') or os.environ.get('EMERGENT_EMAIL_KEY'))


def _from_name():
    return os.environ.get('EMAIL_FROM_NAME', 'Glenntek')


def _send_smtp(to, subject, html):
    """One message per address over one connection, so the people who receive it do not see each other's addresses."""
    host = os.environ['SMTP_HOST']
    port = int(os.environ.get('SMTP_PORT', '587'))
    sender = os.environ.get('SMTP_FROM') or os.environ.get('SMTP_USER', '')
    context = ssl.create_default_context()
    if port == 465:
        server = smtplib.SMTP_SSL(host, port, timeout=25, context=context)
    else:
        server = smtplib.SMTP(host, port, timeout=25)
        server.starttls(context=context)
    try:
        if os.environ.get('SMTP_USER'):
            server.login(os.environ['SMTP_USER'], os.environ.get('SMTP_PASSWORD', ''))
        for address in to:
            message = EmailMessage()
            message['Subject'] = subject
            message['From'] = formataddr((_from_name(), sender))
            message['To'] = address
            message.set_content('Abra este email num programa que mostre HTML. / Open this email in a program that shows HTML.')
            message.add_alternative(html, subtype='html')
            server.send_message(message)
    finally:
        server.quit()


async def send_mail(to, subject, html):
    """Returns 'sent', 'failed' or 'not_configured'. Never raises: an email must not break an order or an alert."""
    to = [address for address in dict.fromkeys(to) if address]
    if not to:
        return 'failed'
    if not mail_configured():
        return 'not_configured'
    try:
        _assert_safe_email(subject, html)
        if os.environ.get('SMTP_HOST'):
            await asyncio.to_thread(_send_smtp, to, subject, html)
        else:
            async with httpx.AsyncClient(timeout=25) as client:
                for address in to:          # one each, so they do not see each other's addresses
                    result = await client.post(f'{EMAIL_BASE_URL}/api/v1/email/send',
                                               headers={'X-Email-Key': os.environ['EMERGENT_EMAIL_KEY']},
                                               json={'to': [address], 'subject': subject, 'html': html, 'from_name': _from_name()})
                    result.raise_for_status()
        return 'sent'
    except Exception:
        log.exception('Email not sent: %s', subject)
        return 'failed'


def layout(title, paragraphs, button=None, footer=''):
    """One plain, readable email. `paragraphs` are already-safe HTML strings; `button` is (text, https address)."""
    body = ''.join(f'<p style="margin:0 0 14px;font-size:15px;line-height:1.55;color:#1c2b28">{p}</p>' for p in paragraphs)
    action = ''
    if button:
        text, link = button
        action = (f'<p style="margin:22px 0"><a href="{escape(link, quote=True)}" '
                  f'style="background:#0e5b52;color:#ffffff;padding:13px 22px;border-radius:8px;'
                  f'text-decoration:none;font-weight:bold;font-size:15px;display:inline-block">{escape(text)}</a></p>')
    return (f'<table role="presentation" width="100%" style="background:#f3f7f6"><tr><td style="padding:24px 12px">'
            f'<table role="presentation" width="100%" style="max-width:560px;margin:0 auto;background:#ffffff;border-radius:12px">'
            f'<tr><td style="padding:26px 26px 8px;font-family:Arial,Helvetica,sans-serif">'
            f'<div style="font-size:20px;font-weight:bold;color:#1e5a96;margin-bottom:18px">Glenntek</div>'
            f'<h1 style="margin:0 0 16px;font-size:21px;line-height:1.3;color:#093f39">{escape(title)}</h1>'
            f'{body}{action}'
            f'<p style="margin:22px 0 18px;font-size:12px;line-height:1.5;color:#6b7a77">{footer}</p>'
            f'</td></tr></table></td></tr></table>')
