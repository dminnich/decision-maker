import html as html_mod
from datetime import datetime, timedelta, timezone

import aiosmtplib
import structlog
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.models import EmailRateLimit

logger = structlog.get_logger()


async def check_rate_limit(email: str, db: AsyncSession, settings: Settings) -> bool:
    cutoff = datetime.now(timezone.utc) - timedelta(seconds=settings.email_rate_limit_window_seconds)
    result = await db.execute(
        select(func.count()).select_from(EmailRateLimit).where(
            EmailRateLimit.email == email,
            EmailRateLimit.sent_at >= cutoff,
        )
    )
    count = result.scalar_one()
    return count < settings.email_rate_limit_count


async def record_email_sent(email: str, db: AsyncSession) -> None:
    db.add(EmailRateLimit(email=email))
    await db.flush()


async def send_email(
    to: str,
    subject: str,
    html_body: str,
    settings: Settings,
    attachment: tuple[str, str] | None = None,
) -> None:
    msg = MIMEMultipart()
    msg["From"] = settings.email_from.replace("\r", "").replace("\n", "")
    msg["To"] = to.replace("\r", "").replace("\n", "")
    msg["Subject"] = subject.replace("\r", "").replace("\n", "")
    msg.attach(MIMEText(html_body, "html"))

    if attachment:
        filename, content = attachment
        part = MIMEBase("application", "octet-stream")
        part.set_payload(content.encode())
        encoders.encode_base64(part)
        part.add_header("Content-Disposition", "attachment", filename=filename)
        msg.attach(part)

    try:
        await aiosmtplib.send(
            msg,
            hostname=settings.smtp_host,
            port=settings.smtp_port,
            username=settings.smtp_username or None,
            password=settings.smtp_password or None,
            start_tls=settings.smtp_use_tls,
            use_tls=settings.smtp_use_ssl,
        )
        logger.info("email_sent", to=to, subject=subject)
    except Exception:
        logger.exception("email_send_failed", to=to, subject=subject)
        raise


async def send_signup_email(email: str, verify_url: str, settings: Settings) -> None:
    html = f"""
    <h2>Decision Maker - Pollster Signup</h2>
    <p>Click the link below to complete your signup and receive your API key:</p>
    <p><a href="{verify_url}">{verify_url}</a></p>
    <p>This link expires in 24 hours.</p>
    <p>If you didn't request this, you can safely ignore this email.</p>
    """
    await send_email(email, "Decision Maker - Complete Your Signup", html, settings)


async def send_vote_request_email(
    email: str, question: str, vote_url: str, settings: Settings
) -> None:
    escaped_q = html_mod.escape(question)
    html = f"""
    <h2>Your vote is needed!</h2>
    <p>You've been asked to help decide: <strong>{escaped_q}</strong></p>
    <p>Click the link below to cast your vote:</p>
    <p><a href="{vote_url}">{vote_url}</a></p>
    <p>Your vote link is one-time use. Once you submit your vote, you can't change it.</p>
    """
    await send_email(email, f"Your vote is needed to help decide: {question}", html, settings)


async def send_results_email(
    to: str,
    question: str,
    results_md: str,
    settings: Settings,
    link: str | None = None,
    pollster_email: str = "unknown",
) -> None:
    from app.markdown_renderer import sanitize_filename

    escaped_q = html_mod.escape(question)
    if link:
        html = f"""
        <h2>Decision Results: {escaped_q}</h2>
        <p>The poll has closed. View the results here:</p>
        <p><a href="{link}">{link}</a></p>
        """
        await send_email(to, f"Decision Results: {question}", html, settings)
    else:
        html = f"""
        <h2>Decision Results: {escaped_q}</h2>
        <p>The poll has closed. The results are attached as a markdown file.</p>
        """
        filename = sanitize_filename(question, pollster_email)
        await send_email(to, f"Decision Results: {question}", html, settings, attachment=(filename, results_md))
