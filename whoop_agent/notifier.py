"""
Email notifier for sending daily training and diet plans via Gmail SMTP.
"""
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime

from whoop_agent.logger import log


def send_daily_plan_email(plan: str, recipient_email: str | None = None) -> None:
    """
    Send the daily plan via Gmail SMTP.
    
    Args:
        plan: The generated plan text (markdown format)
        recipient_email: Email to send to. If None, uses RECIPIENT_EMAIL from env.
    
    Raises:
        ValueError: If required environment variables are missing
        smtplib.SMTPException: If email sending fails
    """
    # Get credentials from environment
    sender_email = os.getenv("GMAIL_ADDRESS")
    sender_password = os.getenv("GMAIL_APP_PASSWORD")
    recipient = recipient_email or os.getenv("RECIPIENT_EMAIL")
    
    if not sender_email:
        raise ValueError("GMAIL_ADDRESS not found in environment")
    if not sender_password:
        raise ValueError("GMAIL_APP_PASSWORD not found in environment")
    if not recipient:
        raise ValueError("RECIPIENT_EMAIL not found in environment or not provided")
    
    log.info(f"Preparing email to {recipient}...")
    
    # Create message
    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"WHOOP Daily Plan - {datetime.now().strftime('%B %d, %Y')}"
    msg["From"] = sender_email
    msg["To"] = recipient
    
    # Convert markdown to HTML (basic conversion)
    html_content = _markdown_to_html(plan)
    
    # Attach both plain text and HTML versions
    text_part = MIMEText(plan, "plain")
    html_part = MIMEText(html_content, "html")
    
    msg.attach(text_part)
    msg.attach(html_part)
    
    # Send via Gmail SMTP
    log.info("Connecting to Gmail SMTP...")
    try:
        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            log.debug("Logging in to Gmail...")
            server.login(sender_email, sender_password)
            
            log.info("Sending email...")
            server.send_message(msg)
            
        log.info(f"✅ Email sent successfully to {recipient}")
    
    except smtplib.SMTPAuthenticationError:
        log.error("Gmail authentication failed. Check GMAIL_APP_PASSWORD.")
        raise
    except smtplib.SMTPException as e:
        log.error(f"Failed to send email: {e}")
        raise


def _markdown_to_html(markdown_text: str) -> str:
    """
    Convert markdown to basic HTML for email display.
    
    This is a simple converter for the plan format. For production,
    consider using a library like markdown2 or mistune.
    """
    html = markdown_text
    
    # Headers
    html = html.replace("## ", "<h2>").replace("\n\n", "</h2>\n\n")
    html = html.replace("### ", "<h3>").replace("\n\n", "</h3>\n\n")
    
    # Bold
    import re
    html = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', html)
    
    # Emojis and special formatting
    html = html.replace("🚨", "🚨")
    html = html.replace("🏃‍♂️", "🏃‍♂️")
    html = html.replace("🍽️", "🍽️")
    html = html.replace("📈", "📈")
    html = html.replace("🎯", "🎯")
    
    # Lists
    lines = html.split("\n")
    in_list = False
    result = []
    
    for line in lines:
        if line.strip().startswith("- ") or line.strip().startswith("* "):
            if not in_list:
                result.append("<ul>")
                in_list = True
            result.append(f"<li>{line.strip()[2:]}</li>")
        elif line.strip().startswith(("1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9.")):
            if not in_list:
                result.append("<ol>")
                in_list = True
            result.append(f"<li>{line.strip()[3:]}</li>")
        else:
            if in_list:
                result.append("</ul>" if result[-2].startswith("<ul>") else "</ol>")
                in_list = False
            result.append(line)
    
    if in_list:
        result.append("</ul>")
    
    html = "\n".join(result)
    
    # Paragraphs
    html = html.replace("\n\n", "</p><p>")
    html = f"<p>{html}</p>"
    
    # Wrap in HTML structure
    return f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <style>
            body {{
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
                line-height: 1.6;
                color: #333;
                max-width: 800px;
                margin: 0 auto;
                padding: 20px;
                background-color: #f5f5f5;
            }}
            h2 {{
                color: #2c3e50;
                border-bottom: 2px solid #3498db;
                padding-bottom: 10px;
            }}
            h3 {{
                color: #34495e;
                margin-top: 20px;
            }}
            strong {{
                color: #e74c3c;
            }}
            ul, ol {{
                margin-left: 20px;
            }}
            li {{
                margin-bottom: 8px;
            }}
            p {{
                margin-bottom: 15px;
            }}
        </style>
    </head>
    <body>
        {html}
    </body>
    </html>
    """
