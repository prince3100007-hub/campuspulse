
import os
import re
import json
import hmac
import uuid
import time
import hashlib
import secrets
import traceback
import mimetypes
from pathlib import Path
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs
from http.cookies import SimpleCookie

from database import initialize_database, get_connection, get_analytics_data
from complaint_manager import (
    register_complaint,
    get_all_complaints,
    update_complaint_status
)

# =========================================================
# CONFIGURATION
# =========================================================

BASE_DIR = Path(__file__).resolve().parent
TEMPLATE_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
UPLOAD_DIR = BASE_DIR / "uploads"

HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT", 8000))

RECOVERY_KEY = os.environ.get("ADMIN_RECOVERY_KEY", "")
SESSION_COOKIE = "campuspulse_admin_session"
SESSION_DURATION = 8 * 60 * 60
PASSWORD_ITERATIONS = 600_000
MAX_REQUEST_SIZE = 8 * 1024 * 1024

SESSIONS = {}

# =========================================================
# DATABASE AUTHENTICATION
# =========================================================

def initialize_admin_auth():

    connection = get_connection()

    try:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS admin_auth (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                password_hash TEXT NOT NULL,
                password_salt TEXT NOT NULL,
                recovery_hash TEXT NOT NULL,
                recovery_salt TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        connection.commit()

    finally:
        connection.close()


def get_admin_record():

    connection = get_connection()

    try:
        return connection.execute(
            "SELECT * FROM admin_auth WHERE id = 1"
        ).fetchone()

    finally:
        connection.close()


def hash_secret(secret, salt):

    return hashlib.pbkdf2_hmac(
        "sha256",
        secret.encode("utf-8"),
        salt,
        PASSWORD_ITERATIONS
    ).hex()


def admin_exists():

    return get_admin_record() is not None


def create_admin(password):

    if not RECOVERY_KEY:
        raise ValueError(
            "ADMIN_RECOVERY_KEY is not configured. "
            "Set it before creating the admin account."
        )

    password_salt = secrets.token_bytes(32)
    recovery_salt = secrets.token_bytes(32)

    password_hash = hash_secret(password, password_salt)
    recovery_hash = hash_secret(RECOVERY_KEY, recovery_salt)

    connection = get_connection()

    try:
        connection.execute("""
            INSERT INTO admin_auth (
                id, password_hash, password_salt,
                recovery_hash, recovery_salt,
                created_at, updated_at
            )
            VALUES (1, ?, ?, ?, ?, datetime('now'), datetime('now'))
        """, (
            password_hash,
            password_salt.hex(),
            recovery_hash,
            recovery_salt.hex()
        ))

        connection.commit()

    finally:
        connection.close()


def verify_admin_password(password):

    record = get_admin_record()

    if not record:
        return False

    candidate = hash_secret(
        password,
        bytes.fromhex(record["password_salt"])
    )

    return hmac.compare_digest(
        candidate,
        record["password_hash"]
    )


def verify_recovery_key(recovery_key):

    record = get_admin_record()

    if not record:
        return False

    candidate = hash_secret(
        recovery_key,
        bytes.fromhex(record["recovery_salt"])
    )

    return hmac.compare_digest(
        candidate,
        record["recovery_hash"]
    )


def reset_admin_password(new_password):

    password_salt = secrets.token_bytes(32)
    password_hash = hash_secret(new_password, password_salt)

    connection = get_connection()

    try:
        connection.execute("""
            UPDATE admin_auth
            SET password_hash = ?,
                password_salt = ?,
                updated_at = datetime('now')
            WHERE id = 1
        """, (
            password_hash,
            password_salt.hex()
        ))

        connection.commit()

    finally:
        connection.close()


# =========================================================
# SESSION MANAGEMENT
# =========================================================

def create_session():

    token = secrets.token_urlsafe(48)

    SESSIONS[token] = {
        "created": time.time(),
        "expires": time.time() + SESSION_DURATION
    }

    return token


def get_session_token(handler):

    cookie = SimpleCookie()

    try:
        cookie.load(handler.headers.get("Cookie", ""))
        morsel = cookie.get(SESSION_COOKIE)

        return morsel.value if morsel else None

    except Exception:
        return None


def is_authenticated(handler):

    token = get_session_token(handler)

    if not token:
        return False

    session = SESSIONS.get(token)

    if not session:
        return False

    if session["expires"] < time.time():
        SESSIONS.pop(token, None)
        return False

    return True


def set_session_cookie(handler, token):

    handler.send_header(
        "Set-Cookie",
        f"{SESSION_COOKIE}={token}; HttpOnly; SameSite=Strict; "
        f"Path=/; Max-Age={SESSION_DURATION}"
        + ("; Secure" if os.environ.get("RENDER") else "")
    )


def clear_session(handler):

    token = get_session_token(handler)

    if token:
        SESSIONS.pop(token, None)

    handler.send_header(
        "Set-Cookie",
        f"{SESSION_COOKIE}=; HttpOnly; SameSite=Strict; "
        "Path=/; Max-Age=0"
    )


# =========================================================
# HTML PAGES
# =========================================================

def auth_page(title, description, form_html):

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} | CampusPulse</title>
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{font-family:Arial,sans-serif;background:#f2f4fb;
min-height:100vh;display:grid;place-items:center;padding:20px;color:#182344}}
.card{{width:100%;max-width:440px;background:white;padding:38px;
border-radius:22px;box-shadow:0 18px 55px #17255416}}
.logo{{font-size:25px;font-weight:900;color:#263fbd;margin-bottom:25px}}
.logo span{{color:#8155e9}}
.tag{{font-size:11px;letter-spacing:1.5px;color:#6c63d9;font-weight:bold}}
h1{{font-size:27px;margin:12px 0}}
p{{color:#718096;font-size:14px;line-height:1.6;margin-bottom:22px}}
label{{display:block;font-size:13px;font-weight:bold;margin:16px 0 7px}}
input{{width:100%;padding:14px;border:1px solid #dce1ef;border-radius:10px;
font-size:14px;outline:none}}
input:focus{{border-color:#5148d9}}
button{{width:100%;padding:14px;border:0;border-radius:10px;
background:linear-gradient(100deg,#315efb,#7952e9);color:white;
font-size:14px;font-weight:bold;margin-top:22px;cursor:pointer}}
a{{display:block;text-align:center;margin-top:18px;color:#5148d9;
text-decoration:none;font-size:13px;font-weight:bold}}
.note{{font-size:12px;color:#8490a5;margin-top:18px}}
</style>
</head>
<body>
<section class="card">
<div class="logo">Campus<span>Pulse.</span></div>
<div class="tag">ADMINISTRATION CONTROL CENTER</div>
<h1>{escape(title)}</h1>
<p>{escape(description)}</p>
{form_html}
</section>
</body>
</html>"""


def setup_page():

    form = """
    <form method="POST" action="/setup">
        <label>Create Admin Password</label>
        <input type="password" name="password"
        minlength="12" required autocomplete="new-password">

        <label>Confirm Admin Password</label>
        <input type="password" name="confirm_password"
        minlength="12" required autocomplete="new-password">

        <button type="submit">Create Admin Account</button>
    </form>
    <div class="note">Use at least 12 characters. Your recovery key
    is configured separately on the server.</div>
    """

    return auth_page(
        "First-Time Admin Setup",
        "Create your administrator password to secure CampusPulse.",
        form
    )


def login_page():

    form = """
    <form method="POST" action="/login">
        <label>Admin Password</label>
        <input type="password" name="password"
        required autocomplete="current-password">

        <button type="submit">Login to Dashboard</button>
    </form>
    <a href="/forgot">Forgot Password?</a>
    """

    return auth_page(
        "Admin Login",
        "Enter your administrator password to continue.",
        form
    )


def forgot_page():

    form = """
    <form method="POST" action="/reset-password">
        <label>Recovery Key</label>
        <input type="password" name="recovery_key" required>

        <label>New Password</label>
        <input type="password" name="new_password"
        minlength="12" required autocomplete="new-password">

        <label>Confirm New Password</label>
        <input type="password" name="confirm_password"
        minlength="12" required autocomplete="new-password">

        <button type="submit">Reset Password</button>
    </form>
    <a href="/admin">Back to Login</a>
    """

    return auth_page(
        "Reset Admin Password",
        "Verify your recovery key and create a new password.",
        form
    )


def message_page(title, message, status=200, details=None):

    cards = ""

    if details:
        for key, value in details.items():
            cards += (
                f"<p><b>{escape(str(key))}:</b> "
                f"{escape(str(value))}</p>"
            )

    page = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} | CampusPulse</title>
<style>
body{{font-family:Arial;background:#f3f5ff;display:grid;
place-items:center;min-height:100vh;padding:20px;color:#182344}}
.card{{background:white;padding:40px;border-radius:20px;
max-width:600px;width:100%;box-shadow:0 15px 50px #17255418}}
h1{{margin-bottom:15px}}p{{margin:12px 0;line-height:1.6;color:#64748b}}
a{{display:inline-block;margin-top:20px;color:#5148d9;text-decoration:none}}
</style>
</head>
<body>
<div class="card">
<h1>{escape(title)}</h1>
<p>{escape(message)}</p>
{cards}
<a href="/">Back to Home</a>
</div>
</body>
</html>"""

    return page


# =========================================================
# ANALYTICS
# =========================================================

def get_status_count(data, name):

    for key, value in data.items():
        if str(key).strip().lower() == name.lower():
            return int(value)

    return 0


def prepare_analytics():

    analytics = get_analytics_data()
    complaints = get_all_complaints(include_sensitive=True)

    status = analytics.get("status", {})

    recent = []

    for complaint in complaints[:10]:

        recent.append({
            "id": complaint.get("complaint_id", "-"),
            "category": complaint.get("category", "-"),
            "location": complaint.get("location", "-"),
            "building": complaint.get("building", "-"),
            "priority": complaint.get("priority", "-"),
            "status": complaint.get("status", "-")
        })

    return {
        "total": analytics.get("total", 0),
        "pending": get_status_count(status, "Pending"),
        "in_progress": get_status_count(status, "In Progress"),
        "resolved": get_status_count(status, "Resolved"),
        "categories": analytics.get("category", {}),
        "buildings": analytics.get("building", {}),
        "recent": recent
    }


# =========================================================
# REQUEST HANDLER
# =========================================================

class CampusPulseHandler(BaseHTTPRequestHandler):

    def log_message(self, format, *args):
        print(
            f"[{self.log_date_time_string()}] "
            f"{format % args}"
        )

    def send_html(self, content, status=200, extra_headers=None):

        data = content.encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "same-origin")

        if extra_headers:
            for key, value in extra_headers:
                self.send_header(key, value)

        self.end_headers()
        self.wfile.write(data)

    def send_json(self, data, status=200):

        response = json.dumps(
            data,
            ensure_ascii=False
        ).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(response)

    def redirect(self, location):

        self.send_response(303)
        self.send_header("Location", location)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def load_template(self, filename):

        path = TEMPLATE_DIR / filename

        return path.read_text(encoding="utf-8")

    def require_admin(self):

        if is_authenticated(self):
            return True

        self.redirect("/admin")
        return False

    def parse_form(self):

        length = int(self.headers.get("Content-Length", "0"))

        if length > MAX_REQUEST_SIZE:
            raise ValueError("Request is too large.")

        raw = self.rfile.read(length)

        content_type = self.headers.get("Content-Type", "")

        if "application/x-www-form-urlencoded" in content_type:

            decoded = raw.decode("utf-8")
            parsed = parse_qs(decoded, keep_blank_values=True)

            return {
                key: values[0].strip()
                for key, values in parsed.items()
            }

        if "multipart/form-data" in content_type:

            from email.parser import BytesParser
            from email.policy import default

            message = BytesParser(policy=default).parsebytes(
                b"Content-Type: " + content_type.encode()
                + b"\r\nMIME-Version: 1.0\r\n\r\n" + raw
            )

            result = {}

            for part in message.iter_parts():

                name = part.get_param(
                    "name",
                    header="content-disposition"
                )

                if not name:
                    continue

                filename = part.get_filename()
                payload = part.get_payload(decode=True) or b""

                if filename:
                    result[name] = {
                        "filename": filename,
                        "content": payload,
                        "content_type": part.get_content_type()
                    }
                else:
                    charset = part.get_content_charset() or "utf-8"
                    result[name] = payload.decode(
                        charset,
                        errors="replace"
                    ).strip()

            return result

        return {}

    def do_GET(self):

        path = urlparse(self.path).path

        try:

            # PUBLIC PAGES

            if path == "/":
                self.send_html(self.load_template("index.html"))
                return

            if path == "/student":
                self.send_html(self.load_template("student.html"))
                return

            # ADMIN AUTHENTICATION PAGES

            if path == "/admin":

                if not admin_exists():
                    self.send_html(setup_page())
                    return

                if not is_authenticated(self):
                    self.send_html(login_page())
                    return

                complaints = get_all_complaints(include_sensitive=True)

                rows = ""

                for complaint in complaints:

                    rows += "<tr>"

                    for key, value in complaint.items():

                        safe = escape(
                            str(value if value is not None else "")
                        )

                        rows += f"<td>{safe}</td>"

                    rows += "</tr>"

                if complaints:

                    headers = "".join(
                        f"<th>{escape(str(key))}</th>"
                        for key in complaints[0].keys()
                    )

                    table = f"""
                    <div style="overflow-x:auto">
                    <table border="1" cellpadding="8">
                    <tr>{headers}</tr>
                    {rows}
                    </table>
                    </div>
                    """

                else:
                    table = "<p>No complaints found.</p>"

                content = self.load_template("admin.html")

                content = content.replace(
                    "<!-- COMPLAINTS -->",
                    table
                )

                logout = """
                <form action="/logout" method="POST"
                style="display:inline;margin-left:15px">
                <button type="submit">Logout</button>
                </form>
                """

                content = content.replace("</nav>", logout + "</nav>")

                self.send_html(content)
                return

            if path == "/forgot":

                if not admin_exists():
                    self.redirect("/admin")
                    return

                self.send_html(forgot_page())
                return

            # PROTECTED ANALYTICS

            if path == "/analytics":

                if not self.require_admin():
                    return

                self.send_html(self.load_template("analytics.html"))
                return

            if path == "/api/analytics":

                if not self.require_admin():
                    return

                self.send_json(prepare_analytics())
                return

            # STATIC FILES

            if path.startswith("/static/"):

                relative = path.removeprefix("/static/")
                file_path = (STATIC_DIR / relative).resolve()

                if not file_path.is_relative_to(STATIC_DIR.resolve()):
                    self.send_error(403)
                    return

                if not file_path.is_file():
                    self.send_error(404)
                    return

                data = file_path.read_bytes()
                content_type = (
                    mimetypes.guess_type(file_path.name)[0]
                    or "application/octet-stream"
                )

                self.send_response(200)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return

            # ADMIN UPLOADED IMAGES

            if path.startswith("/uploads/"):

                if not self.require_admin():
                    return

                relative = path.removeprefix("/uploads/")
                file_path = (UPLOAD_DIR / relative).resolve()

                if not file_path.is_relative_to(UPLOAD_DIR.resolve()):
                    self.send_error(403)
                    return

                if not file_path.is_file():
                    self.send_error(404)
                    return

                data = file_path.read_bytes()

                self.send_response(200)
                self.send_header(
                    "Content-Type",
                    mimetypes.guess_type(file_path.name)[0]
                    or "application/octet-stream"
                )
                self.send_header("Content-Length", str(len(data)))
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(data)
                return

            self.send_error(404, "Page not found")

        except Exception as error:

            traceback.print_exc()

            self.send_html(
                message_page("Server Error", str(error), 500),
                500
            )

    # =====================================================
    # POST REQUESTS
    # =====================================================

    def do_POST(self):

        path = urlparse(self.path).path

        try:

            form = self.parse_form()

            def value(name, default=""):
                item = form.get(name, default)

                if isinstance(item, dict):
                    return item

                return str(item).strip()

            # FIRST-TIME ADMIN SETUP

            if path == "/setup":

                if admin_exists():
                    self.redirect("/admin")
                    return

                password = value("password")
                confirm = value("confirm_password")

                if not RECOVERY_KEY:
                    raise ValueError(
                        "Recovery key is not configured on the server."
                    )

                if len(password) < 12:
                    raise ValueError(
                        "Password must contain at least 12 characters."
                    )

                if password != confirm:
                    raise ValueError("Passwords do not match.")

                create_admin(password)

                self.send_html(
                    message_page(
                        "Admin Account Created",
                        "Your administrator account is ready. "
                        "Please log in using your new password."
                    )
                )
                return

            # ADMIN LOGIN

            if path == "/login":

                if not admin_exists():
                    self.redirect("/admin")
                    return

                password = value("password")

                if not verify_admin_password(password):
                    self.send_html(
                        auth_page(
                            "Login Failed",
                            "Incorrect password. Please try again.",
                            '<a href="/admin">Back to Login</a>'
                        ),
                        401
                    )
                    return

                token = create_session()

                response = auth_page(
                    "Login Successful",
                    "Welcome to CampusPulse Admin Dashboard.",
                    '<a href="/admin">Open Dashboard</a>'
                )

                self.send_html(
                    response,
                    extra_headers=[(
                        "Set-Cookie",
                        f"{SESSION_COOKIE}={token}; HttpOnly; "
                        f"SameSite=Strict; Path=/; Max-Age={SESSION_DURATION}"
                        + ("; Secure" if os.environ.get("RENDER") else "")
                    )]
                )
                return

            # FORGOT PASSWORD / RESET

            if path == "/reset-password":

                if not admin_exists():
                    self.redirect("/admin")
                    return

                recovery_key = value("recovery_key")
                new_password = value("new_password")
                confirm = value("confirm_password")

                if not verify_recovery_key(recovery_key):
                    self.send_html(
                        auth_page(
                            "Recovery Failed",
                            "The recovery key is incorrect.",
                            '<a href="/forgot">Try Again</a>'
                        ),
                        401
                    )
                    return

                if len(new_password) < 12:
                    raise ValueError(
                        "New password must contain at least 12 characters."
                    )

                if new_password != confirm:
                    raise ValueError("New passwords do not match.")

                reset_admin_password(new_password)

                self.send_html(
                    message_page(
                        "Password Reset Successfully",
                        "Your admin password has been changed. "
                        "You can now log in using your new password."
                    )
                )
                return

            # LOGOUT

            if path == "/logout":

                if not is_authenticated(self):
                    self.redirect("/admin")
                    return

                self.send_response(303)
                self.send_header("Location", "/admin")
                clear_session(self)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return

            # STUDENT COMPLAINT SUBMISSION

            if path == "/submit":

                student_name = value("student_name")
                category = value("category")
                location = value("location")
                description = value("description")

                severity = int(value("severity"))
                affected_people = int(value("affected_people"))

                building = value("building")
                email = value("email")
                feedback = value("feedback")

                image_path = None
                image = form.get("image")

                if isinstance(image, dict) and image.get("content"):

                    filename = image.get("filename", "")
                    content = image["content"]

                    if len(content) > 5 * 1024 * 1024:
                        raise ValueError("Image must be under 5 MB.")

                    extension = Path(filename).suffix.lower()

                    allowed = {
                        ".jpg": "image/jpeg",
                        ".jpeg": "image/jpeg",
                        ".png": "image/png",
                        ".webp": "image/webp"
                    }

                    if extension not in allowed:
                        raise ValueError(
                            "Only JPG, PNG and WEBP images are allowed."
                        )

                    if image["content_type"] not in allowed.values():
                        raise ValueError("Invalid image type.")

                    signatures = {
                        ".jpg": content.startswith(b"\xff\xd8\xff"),
                        ".jpeg": content.startswith(b"\xff\xd8\xff"),
                        ".png": content.startswith(b"\x89PNG\r\n\x1a\n"),
                        ".webp": (
                            content.startswith(b"RIFF")
                            and content[8:12] == b"WEBP"
                        )
                    }

                    if not signatures.get(extension, False):
                        raise ValueError("Image file content is invalid.")

                    UPLOAD_DIR.mkdir(exist_ok=True)

                    safe_name = secrets.token_hex(16) + extension
                    destination = UPLOAD_DIR / safe_name
                    destination.write_bytes(content)

                    image_path = str(destination.relative_to(BASE_DIR))

                complaint_id, priority, department = register_complaint(
                    student_name=student_name,
                    category=category,
                    location=location,
                    description=description,
                    severity=severity,
                    affected_people=affected_people,
                    building=building,
                    email=email,
                    feedback=feedback,
                    image_path=image_path
                )

                self.send_html(
                    message_page(
                        "Complaint Submitted Successfully!",
                        "Your complaint has been registered successfully.",
                        details={
                            "Complaint ID": complaint_id,
                            "Priority": priority,
                            "Department": department
                        }
                    )
                )
                return

            # ADMIN STATUS UPDATE

            if path == "/update":

                if not self.require_admin():
                    return

                complaint_id = value("complaint_id")
                status = value("status")

                if status not in (
                    "Pending",
                    "In Progress",
                    "Resolved"
                ):
                    raise ValueError("Invalid complaint status.")

                updated = update_complaint_status(
                    complaint_id,
                    status
                )

                if not updated:
                    raise ValueError("Complaint ID not found.")

                self.send_html(
                    message_page(
                        "Status Updated Successfully",
                        f"Complaint {complaint_id} status is now {status}."
                    )
                )
                return

            self.send_error(404, "Page not found")

        except ValueError as error:

            self.send_html(
                message_page("Invalid Input", str(error), 400),
                400
            )

        except Exception as error:

            traceback.print_exc()

            self.send_html(
                message_page("Server Error", str(error), 500),
                500
            )


# =========================================================
# START SERVER
# =========================================================

if __name__ == "__main__":

    initialize_database()
    initialize_admin_auth()

    UPLOAD_DIR.mkdir(exist_ok=True)

    server = ThreadingHTTPServer(
        (HOST, PORT),
        CampusPulseHandler
    )

    print("=" * 45)
    print("       CAMPUSPULSE WEB APPLICATION")
    print("=" * 45)
    print("Server started successfully!")
    print("Homepage : http://localhost:8000")
    print("Student  : http://localhost:8000/student")
    print("Admin    : http://localhost:8000/admin")
    print("Analytics: http://localhost:8000/analytics")
    print("=" * 45)

    try:
        server.serve_forever()

    except KeyboardInterrupt:
        print("\nCampusPulse server stopped.")

    finally:
        server.server_close()
