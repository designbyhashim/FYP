
import os
import re
import hmac
import time
import bcrypt

from dotenv import load_dotenv

load_dotenv()

from database import get_connection


# --------------------------------------------------
# LOGIN SECURITY SETTINGS
# --------------------------------------------------

MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_DURATION = 15 * 60  # 15 minutes


# --------------------------------------------------
# DATABASE CONNECTION HELPER
# --------------------------------------------------

def create_login_attempts_table():
    """Create the login attempts table if it does not exist."""

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS login_attempts (
                email TEXT PRIMARY KEY,
                failed_attempts INTEGER DEFAULT 0,
                locked_until REAL DEFAULT 0
            )
        """)

        conn.commit()

    finally:
        conn.close()


# --------------------------------------------------
# TEACHER REGISTRATION ACCESS CODE
# --------------------------------------------------

def get_teacher_registration_code():
    return os.getenv("GRADUPREDICT_TEACHER_CODE", "")


# --------------------------------------------------
# USER REGISTRATION
# --------------------------------------------------

def register_user(full_name, email, password, role, teacher_code=None):

    if role not in ("student", "teacher"):
        return False, "Invalid account role."

    if not full_name.strip() or not email.strip() or not password:
        return False, "All fields are required."

    email = email.strip().lower()

    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        return False, "Please enter a valid email address."

    if len(password) < 8:
        return False, "Password must contain at least 8 characters."

    # Teacher registration security
    if role == "teacher":

        expected_code = get_teacher_registration_code()

        if not expected_code:
            return False, (
                "Teacher registration is currently disabled. "
                "Contact the administrator."
            )

        if not hmac.compare_digest(
            teacher_code or "",
            expected_code
        ):
            return False, "Invalid teacher registration code."

    password_hash = bcrypt.hashpw(
        password.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO users (
                full_name,
                email,
                password_hash,
                role
            )
            VALUES (?, ?, ?, ?)
        """, (
            full_name.strip(),
            email,
            password_hash,
            role
        ))

        conn.commit()

        return True, "Registration successful!"

    except Exception as error:

        if "UNIQUE constraint failed" in str(error):
            return False, "This email is already registered."

        return False, "Registration failed. Please try again."

    finally:
        conn.close()


# --------------------------------------------------
# RECORD FAILED LOGIN ATTEMPT
# --------------------------------------------------

def record_failed_attempt(email):

    create_login_attempts_table()

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT failed_attempts
            FROM login_attempts
            WHERE email = ?
        """, (email,))

        record = cursor.fetchone()

        attempts = record[0] if record else 0
        attempts += 1

        locked_until = 0

        if attempts >= MAX_LOGIN_ATTEMPTS:
            locked_until = time.time() + LOCKOUT_DURATION

        cursor.execute("""
            INSERT OR REPLACE INTO login_attempts (
                email,
                failed_attempts,
                locked_until
            )
            VALUES (?, ?, ?)
        """, (
            email,
            attempts,
            locked_until
        ))

        conn.commit()

        return attempts, locked_until

    finally:
        conn.close()


# --------------------------------------------------
# CHECK ACCOUNT LOCK STATUS
# --------------------------------------------------

def get_lock_status(email):

    create_login_attempts_table()

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT failed_attempts, locked_until
            FROM login_attempts
            WHERE email = ?
        """, (email,))

        record = cursor.fetchone()

        if not record:
            return False, 0

        failed_attempts = record[0]
        locked_until = record[1] or 0

        current_time = time.time()

        if locked_until > current_time:
            remaining_seconds = int(locked_until - current_time)

            remaining_minutes = (
                remaining_seconds + 59
            ) // 60

            return True, remaining_minutes

        # Reset expired lockout
        if locked_until > 0:
            cursor.execute("""
                DELETE FROM login_attempts
                WHERE email = ?
            """, (email,))

            conn.commit()

        return False, 0

    finally:
        conn.close()


# --------------------------------------------------
# RESET FAILED LOGIN ATTEMPTS
# --------------------------------------------------

def reset_login_attempts(email):

    create_login_attempts_table()

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            DELETE FROM login_attempts
            WHERE email = ?
        """, (email,))

        conn.commit()

    finally:
        conn.close()


# --------------------------------------------------
# USER LOGIN
# --------------------------------------------------

def login_user(email, password):

    if not email or not password:
        return None

    email = email.strip().lower()

    # Check whether account is temporarily locked
    is_locked, remaining_minutes = get_lock_status(email)

    if is_locked:
        return None

    conn = get_connection()

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                id,
                full_name,
                email,
                password_hash,
                role,
                created_at
            FROM users
            WHERE email = ?
        """, (email,))

        record = cursor.fetchone()

        if not record:
            record_failed_attempt(email)
            return None

        # Support both sqlite3.Row and ordinary tuple results
        if hasattr(record, "keys"):
            user = dict(record)
        else:
            columns = [
                column[0]
                for column in cursor.description
            ]
            user = dict(zip(columns, record))

        stored_password = user["password_hash"]

        password_is_correct = bcrypt.checkpw(
            password.encode("utf-8"),
            stored_password.encode("utf-8")
        )

        if not password_is_correct:

            record_failed_attempt(email)

            return None

        # Successful login: clear failed attempts
        reset_login_attempts(email)

        user.pop("password_hash", None)

        return user

    except Exception as error:
        print("Login error:", error)
        return None

    finally:
        conn.close()
