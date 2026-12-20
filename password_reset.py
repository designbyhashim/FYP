
import os
import re
import smtplib
import secrets
import hashlib
import bcrypt

from datetime import datetime, timedelta
from email.message import EmailMessage

from dotenv import load_dotenv

load_dotenv()

from database import get_connection


# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

OTP_EXPIRY_MINUTES = 10

SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587
SMTP_TIMEOUT = 30


# --------------------------------------------------
# CREATE PASSWORD RESET TABLE
# --------------------------------------------------

def initialize_password_reset():

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS password_resets (
                email TEXT PRIMARY KEY,
                otp_hash TEXT NOT NULL,
                expires_at TEXT NOT NULL
            )
        """)

        conn.commit()

    finally:
        conn.close()


# --------------------------------------------------
# SEND OTP EMAIL USING GMAIL STARTTLS
# --------------------------------------------------

def send_reset_email(email, otp):

    sender_email = os.getenv("GRADUPREDICT_EMAIL")
    app_password = os.getenv("GRADUPREDICT_EMAIL_PASSWORD")

    if not sender_email or not app_password:

        return False, (
            "Email configuration is missing. "
            "Please configure Gmail environment variables."
        )

    # Remove spaces from Gmail App Password
    app_password = app_password.replace(" ", "")

    message = EmailMessage()

    message["Subject"] = "GraduPredict Password Reset"
    message["From"] = sender_email
    message["To"] = email

    message.set_content(f"""
Hello,

We received a request to reset your GraduPredict password.

Your verification code is:

{otp}

This code will expire in {OTP_EXPIRY_MINUTES} minutes.

If you did not request a password reset, please ignore this email.

GraduPredict Support Team
""")

    try:

        # Connect to Gmail SMTP
        with smtplib.SMTP(
            SMTP_SERVER,
            SMTP_PORT,
            timeout=SMTP_TIMEOUT
        ) as server:

            # Identify client
            server.ehlo()

            # Enable secure TLS connection
            server.starttls()

            # Identify client again after TLS
            server.ehlo()

            # Gmail authentication
            server.login(
                sender_email,
                app_password
            )

            # Send OTP email
            server.send_message(message)

        return True, "Verification code sent successfully."

    except smtplib.SMTPAuthenticationError as error:

        print("Gmail authentication error:", repr(error))

        return False, (
            "Gmail authentication failed. "
            "Check your Gmail address and App Password."
        )

    except smtplib.SMTPConnectError as error:

        print("SMTP connection error:", repr(error))

        return False, (
            "Unable to establish Gmail SMTP connection."
        )

    except (TimeoutError, OSError) as error:

        print("SMTP network error:", repr(error))

        return False, (
            "Network connection problem while connecting to Gmail."
        )

    except smtplib.SMTPException as error:

        print("SMTP sending error:", repr(error))

        return False, (
            "Gmail SMTP error occurred. "
            "Check the terminal for the exact error."
        )

    except Exception as error:

        print("Unexpected email error:", repr(error))

        return False, (
            f"Unexpected email error: {type(error).__name__}"
        )


# --------------------------------------------------
# REQUEST PASSWORD RESET
# --------------------------------------------------

def request_password_reset(email):

    email = email.strip().lower()

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):

        return False, "Please enter a valid email address."

    initialize_password_reset()

    conn = get_connection()

    try:

        cursor = conn.cursor()

        cursor.execute(
            "SELECT id FROM users WHERE email = ?",
            (email,)
        )

        user = cursor.fetchone()

        if not user:

            return False, "No account was found with this email."

        # Generate secure six-digit OTP
        otp = f"{secrets.randbelow(1000000):06d}"

        # Hash OTP before storing
        otp_hash = hashlib.sha256(
            otp.encode("utf-8")
        ).hexdigest()

        # Set OTP expiry
        expires_at = (
            datetime.utcnow() +
            timedelta(minutes=OTP_EXPIRY_MINUTES)
        ).isoformat()

        cursor.execute("""
            INSERT OR REPLACE INTO password_resets
            (email, otp_hash, expires_at)
            VALUES (?, ?, ?)
        """, (
            email,
            otp_hash,
            expires_at
        ))

        conn.commit()

    finally:

        conn.close()

    # Send OTP email
    success, message = send_reset_email(email, otp)

    if not success:

        # Remove OTP if email delivery fails
        conn = get_connection()

        try:

            cursor = conn.cursor()

            cursor.execute(
                "DELETE FROM password_resets WHERE email = ?",
                (email,)
            )

            conn.commit()

        finally:

            conn.close()

        return False, message

    return True, "Verification code sent to your email."


# --------------------------------------------------
# VERIFY OTP AND RESET PASSWORD
# --------------------------------------------------

def reset_user_password(email, otp, new_password):

    email = email.strip().lower()
    otp = otp.strip()

    if not email or not otp or not new_password:

        return False, "All fields are required."

    if not re.fullmatch(r"\d{6}", otp):

        return False, "Please enter a valid six-digit verification code."

    if len(new_password) < 8:

        return False, "Password must contain at least 8 characters."

    initialize_password_reset()

    conn = get_connection()

    try:

        cursor = conn.cursor()

        cursor.execute("""
            SELECT otp_hash, expires_at
            FROM password_resets
            WHERE email = ?
        """, (email,))

        record = cursor.fetchone()

        if not record:

            return False, "No active verification request found."

        # Support dictionary and tuple database rows
        if hasattr(record, "keys"):

            stored_hash = record["otp_hash"]
            expires_at = record["expires_at"]

        else:

            stored_hash = record[0]
            expires_at = record[1]

        # Check OTP expiry
        expiry_time = datetime.fromisoformat(expires_at)

        if datetime.utcnow() > expiry_time:

            cursor.execute(
                "DELETE FROM password_resets WHERE email = ?",
                (email,)
            )

            conn.commit()

            return False, (
                "Verification code has expired. "
                "Please request a new one."
            )

        # Hash entered OTP
        entered_hash = hashlib.sha256(
            otp.encode("utf-8")
        ).hexdigest()

        # Compare OTP securely
        if not secrets.compare_digest(
            entered_hash,
            stored_hash
        ):

            return False, "Incorrect verification code."

        # Hash new password
        password_hash = bcrypt.hashpw(
            new_password.encode("utf-8"),
            bcrypt.gensalt()
        ).decode("utf-8")

        # Update user password
        cursor.execute("""
            UPDATE users
            SET password_hash = ?
            WHERE email = ?
        """, (
            password_hash,
            email
        ))

        if cursor.rowcount == 0:

            return False, "User account was not found."

        # Delete used OTP
        cursor.execute(
            "DELETE FROM password_resets WHERE email = ?",
            (email,)
        )

        conn.commit()

        return True, "Password updated successfully!"

    finally:

        conn.close()
