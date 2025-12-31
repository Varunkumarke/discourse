import os
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv

load_dotenv()


# -------------------------
# Create SMTP transporter
# -------------------------
def create_transporter():
    """
    For production:
    Replace Ethereal with real SMTP credentials (Gmail, SendGrid, etc.)
    """
    server = smtplib.SMTP("smtp.ethereal.email", 587)
    server.starttls()

    user = os.getenv("ETHEREAL_USER", "your-email@example.com")
    password = os.getenv("ETHEREAL_PASS", "your-password")

    server.login(user, password)
    return server


# -------------------------
# Send Email
# -------------------------
def send_email(to, subject, text):
    try:
        # Development / testing (same as Node version)
        print("Email would be sent:")
        print("To:", to)
        print("Subject:", subject)
        print("Body:", text)

        # -------------------------
        # Uncomment for production
        # -------------------------
        """
        server = create_transporter()

        msg = EmailMessage()
        msg["From"] = "Auth System <noreply@authsystem.com>"
        msg["To"] = to
        msg["Subject"] = subject
        msg.set_content(text)

        server.send_message(msg)
        server.quit()
        """

        return True

    except Exception as e:
        print("Email sending error:", e)
        return False
