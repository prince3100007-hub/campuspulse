import traceback
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
from pathlib import Path
from html import escape
import json
import mimetypes

from database import initialize_database, get_analytics_data

from complaint_manager import (
    register_complaint,
    get_all_complaints,
    update_complaint_status
)


# ==========================================
# CAMPUSPULSE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).resolve().parent
TEMPLATE_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"

HOST = "0.0.0.0"
PORT = int(os.environ.get("PORT",8000))


# ==========================================
# HELPER FUNCTIONS
# ==========================================

def get_status_count(status_data, status_name):

    for key, value in status_data.items():

        if str(key).strip().lower() == status_name.lower():
            return int(value)

    return 0


def prepare_analytics():

    analytics = get_analytics_data()
    complaints = get_all_complaints()

    status_data = analytics.get("status", {})

    recent = []

    for complaint in complaints[:10]:

        recent.append({
            "id": complaint.get(
                "complaint_id",
                complaint.get("id", "-")
            ),
            "category": complaint.get("category", "-"),
            "location": complaint.get("location", "-"),
            "status": complaint.get("status", "-")
        })

    return {
        "total": analytics.get("total", 0),
        "pending": get_status_count(status_data, "Pending"),
        "in_progress": get_status_count(status_data, "In Progress"),
        "resolved": get_status_count(status_data, "Resolved"),
        "categories": analytics.get("category", {}),
        "buildings": analytics.get("building", {}),
        "recent": recent
    }


# ==========================================
# CAMPUSPULSE REQUEST HANDLER
# ==========================================

class CampusPulseHandler(BaseHTTPRequestHandler):

    # --------------------------------------
    # SEND HTML RESPONSE
    # --------------------------------------

    def send_html(self, content, status=200):

        response = content.encode("utf-8")

        self.send_response(status)

        self.send_header(
            "Content-Type",
            "text/html; charset=utf-8"
        )

        self.send_header(
            "Content-Length",
            str(len(response))
        )

        self.end_headers()

        self.wfile.write(response)


    # --------------------------------------
    # SEND JSON RESPONSE
    # --------------------------------------

    def send_json(self, data, status=200):

        response = json.dumps(
            data,
            ensure_ascii=False
        ).encode("utf-8")

        self.send_response(status)

        self.send_header(
            "Content-Type",
            "application/json; charset=utf-8"
        )

        self.send_header(
            "Content-Length",
            str(len(response))
        )

        self.end_headers()

        self.wfile.write(response)


    # --------------------------------------
    # PREMIUM MESSAGE PAGE
    # --------------------------------------

    def message_page(self, title, message, status=200, details=None):

        is_success = "successfully" in title.lower()
        is_error = status >= 400

        if is_success:

            icon = "✓"
            heading = "Complaint Submitted!"
            subtitle = (
                "Your voice has been heard. Thank you "
                "for helping us improve our campus."
            )
            theme = "success"

        elif is_error:

            icon = "!"
            heading = escape(title)
            subtitle = (
                "Something needs attention. Please review "
                "the information below."
            )
            theme = "error"

        else:

            icon = "✓"
            heading = escape(title)
            subtitle = "Your request has been processed."
            theme = "info"


        # BUILD DETAIL CARDS

        detail_cards = ""

        if details:

            for label, value in details.items():

                detail_cards += f"""
                <div class="detail-card">
                    <span>{escape(str(label))}</span>
                    <strong>{escape(str(value))}</strong>
                </div>
                """


        # HTML PAGE

        page = f"""<!DOCTYPE html>
<html lang="en">

<head>

<meta charset="UTF-8">

<meta name="viewport"
      content="width=device-width, initial-scale=1.0">

<title>{escape(title)} | CampusPulse</title>

<style>

@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Plus+Jakarta+Sans:wght@600;700;800&display=swap');

* {{
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}}

body {{
    font-family: 'DM Sans', sans-serif;
    background: #f3f5ff;
    color: #17213b;
    min-height: 100vh;
}}

nav {{
    height: 75px;
    background: white;
    border-bottom: 1px solid #e8ebf5;
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 0 8%;
}}

.logo {{
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 23px;
    font-weight: 800;
    color: #293fbd;
}}

.logo span {{
    color: #8b5cf6;
}}

nav a {{
    color: #536078;
    text-decoration: none;
    font-weight: 700;
    font-size: 13px;
}}

nav a:hover {{
    color: #4338ca;
}}

main {{
    min-height: calc(100vh - 145px);
    display: flex;
    justify-content: center;
    align-items: center;
    padding: 55px 18px;

    background:
        radial-gradient(
            circle at 10% 10%,
            #e6eaff 0,
            transparent 35%
        ),
        radial-gradient(
            circle at 90% 90%,
            #eee7ff 0,
            transparent 35%
        ),
        #f7f8ff;
}}

.card {{
    width: 100%;
    max-width: 650px;
    background: white;
    border: 1px solid #e9ecf6;
    border-radius: 24px;
    padding: 45px;
    text-align: center;

    box-shadow:
        0 20px 60px rgba(35, 45, 100, .09);
}}

.icon {{
    width: 82px;
    height: 82px;
    margin: 0 auto 23px;

    display: grid;
    place-items: center;

    border-radius: 50%;
    font-size: 42px;
    font-weight: 800;
}}

.success .icon {{
    background: #dcfce7;
    color: #16a34a;
}}

.error .icon {{
    background: #fee2e2;
    color: #dc2626;
}}

.info .icon {{
    background: #e0e7ff;
    color: #4338ca;
}}

.tag {{
    display: inline-block;
    padding: 7px 14px;
    border-radius: 30px;
    font-size: 11px;
    font-weight: 800;
    letter-spacing: 1px;
    margin-bottom: 17px;
}}

.success .tag {{
    color: #15803d;
    background: #dcfce7;
}}

.error .tag {{
    color: #b91c1c;
    background: #fee2e2;
}}

.info .tag {{
    color: #4338ca;
    background: #e0e7ff;
}}

h1 {{
    font-family: 'Plus Jakarta Sans', sans-serif;
    font-size: 30px;
    margin-bottom: 12px;
    color: #192448;
}}

.subtitle {{
    color: #7b849b;
    font-size: 14px;
    line-height: 1.8;
    margin-bottom: 28px;
}}

.details {{
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 12px;
    margin: 25px 0;
    text-align: left;
}}

.detail-card {{
    background: #f6f7ff;
    border: 1px solid #e9eaff;
    border-radius: 13px;
    padding: 17px 13px;
    min-width: 0;
}}

.detail-card span {{
    display: block;
    color: #818ba2;
    font-size: 11px;
    font-weight: 700;
    margin-bottom: 9px;
}}

.detail-card strong {{
    display: block;
    color: #3730a3;
    font-size: 14px;
    overflow-wrap: anywhere;
}}

.message {{
    background: #f8f9ff;
    border-radius: 12px;
    padding: 15px;
    color: #66718a;
    font-size: 13px;
    line-height: 1.7;
    margin: 20px 0 25px;
}}

.buttons {{
    display: flex;
    justify-content: center;
    flex-wrap: wrap;
    gap: 12px;
}}

.btn {{
    display: inline-block;
    padding: 13px 20px;
    border-radius: 10px;
    text-decoration: none;
    font-size: 13px;
    font-weight: 800;
    transition: .2s;
}}

.primary {{
    background: linear-gradient(100deg, #4338ca, #7c3aed);
    color: white;
    box-shadow: 0 7px 18px rgba(79,70,229,.2);
}}

.secondary {{
    background: #eef0ff;
    color: #4338ca;
}}

.btn:hover {{
    transform: translateY(-2px);
}}

footer {{
    background: #172554;
    color: #cbd5e1;
    text-align: center;
    padding: 22px;
    font-size: 12px;
}}

@media(max-width: 600px) {{

    nav {{
        padding: 0 5%;
    }}

    .card {{
        padding: 32px 20px;
    }}

    h1 {{
        font-size: 25px;
    }}

    .details {{
        grid-template-columns: 1fr;
    }}

    .buttons {{
        flex-direction: column;
    }}

    .btn {{
        width: 100%;
    }}

}}

</style>

</head>

<body>

<nav>

    <div class="logo">
        Campus<span>Pulse.</span>
    </div>

    <a href="/">Back to Home</a>

</nav>

<main>

    <section class="card {theme}">

        <div class="icon">
            {icon}
        </div>

        <div class="tag">
            CAMPUSPULSE NOTIFICATION
        </div>

        <h1>{heading}</h1>

        <p class="subtitle">
            {subtitle}
        </p>

        <div class="details">
            {detail_cards}
        </div>

        <div class="message">
            {escape(message)}
        </div>

        <div class="buttons">

            <a href="/" class="btn primary">
                Go to Home →
            </a>

            <a href="/student" class="btn secondary">
                Student Portal
            </a>

            <a href="/admin" class="btn secondary">
                Admin Dashboard
            </a>

        </div>

    </section>

</main>

<footer>
    © 2026 CampusPulse — Smart Campus Problem Reporting System
</footer>

</body>
</html>
"""

        self.send_html(page, status)


    # --------------------------------------
    # LOAD HTML TEMPLATE
    # --------------------------------------

    def load_template(self, filename):

        file_path = TEMPLATE_DIR / filename

        return file_path.read_text(
            encoding="utf-8"
        )


    # --------------------------------------
    # SERVE CSS AND JAVASCRIPT
    # --------------------------------------

    def serve_static(self, path):

        relative_path = path.removeprefix("/static/")

        file_path = (
            STATIC_DIR / relative_path
        ).resolve()

        # SECURITY CHECK

        if not file_path.is_relative_to(STATIC_DIR.resolve()):

            self.send_error(403, "Access denied")
            return

        if not file_path.is_file():

            self.send_error(404, "Static file not found")
            return

        content_type = mimetypes.guess_type(
            file_path.name
        )[0]

        if content_type is None:
            content_type = "application/octet-stream"

        response = file_path.read_bytes()

        self.send_response(200)

        self.send_header(
            "Content-Type",
            content_type
        )

        self.send_header(
            "Content-Length",
            str(len(response))
        )

        self.end_headers()

        self.wfile.write(response)


    # ======================================
    # GET REQUESTS
    # ======================================

    def do_GET(self):

        path = urlparse(self.path).path

        try:

            # STATIC FILES

            if path.startswith("/static/"):

                self.serve_static(path)
                return


            # HOME PAGE

            if path == "/":

                content = self.load_template("index.html")
                self.send_html(content)


            # STUDENT PORTAL

            elif path == "/student":

                content = self.load_template("student.html")
                self.send_html(content)


            # ADMIN PORTAL

            elif path == "/admin":

                complaints = get_all_complaints()

                rows = ""

                for complaint in complaints:

                    rows += "<tr>"

                    for key, value in complaint.items():

                        safe_value = escape(
                            str(value if value is not None else "")
                        )

                        rows += f"<td>{safe_value}</td>"

                    rows += "</tr>"


                if complaints:

                    headers = "".join(
                        "<th>" + escape(str(key)) + "</th>"
                        for key in complaints[0].keys()
                    )

                    table = f"""
                    <table border="1" cellpadding="8">
                        <tr>{headers}</tr>
                        {rows}
                    </table>
                    """

                else:

                    table = "<p>No complaints found.</p>"


                content = self.load_template("admin.html")

                content = content.replace(
                    "<!-- COMPLAINTS -->",
                    table
                )

                self.send_html(content)


            # ANALYTICS DASHBOARD

            elif path == "/analytics":

                content = self.load_template("analytics.html")
                self.send_html(content)


            # ANALYTICS API

            elif path == "/api/analytics":

                analytics_data = prepare_analytics()

                self.send_json(analytics_data)


            # PAGE NOT FOUND

            else:

                self.send_error(404, "Page not found")


        except FileNotFoundError:

            self.message_page(
                "File Not Found",
                "Requested file could not be found.",
                404
            )


        except Exception as error:

            traceback.print_exc()

            self.message_page(
                "Server Error",
                str(error),
                500
            )


    # ======================================
    # POST REQUESTS
    # ======================================

    def do_POST(self):

        path = urlparse(self.path).path

        content_length = int(
            self.headers.get("Content-Length", 0)
        )

        raw_data = self.rfile.read(
            content_length
        ).decode("utf-8")

        form = parse_qs(raw_data)


        def get_value(name, default=""):

            return form.get(name, [default])[0].strip()


        try:

            # STUDENT COMPLAINT SUBMISSION

            if path == "/submit":

                student_name = get_value("student_name")
                category = get_value("category")
                location = get_value("location")
                description = get_value("description")

                severity = int(get_value("severity"))

                affected_people = int(
                    get_value("affected_people")
                )

                building = get_value("building")
                email = get_value("email")
                feedback = get_value("feedback")


                complaint_id, priority, department = (
                    register_complaint(
                        student_name=student_name,
                        category=category,
                        location=location,
                        description=description,
                        severity=severity,
                        affected_people=affected_people,
                        building=building,
                        email=email,
                        feedback=feedback
                    )
                )


                # PREMIUM SUCCESS PAGE

                self.message_page(
                    "Complaint Submitted Successfully!",
                    (
                        "Your complaint has been registered successfully. "
                        "Our campus administration will review it."
                    ),
                    details={
                        "Complaint ID": complaint_id,
                        "Priority": priority,
                        "Department": department
                    }
                )


            # ADMIN STATUS UPDATE

            elif path == "/update":

                complaint_id = get_value("complaint_id")
                

                status = get_value("status")


                if status not in (
                    "Pending",
                    "In Progress",
                    "Resolved"
                ):

                    raise ValueError(
                        "Invalid complaint status."
                    )


                updated = update_complaint_status(
                    complaint_id,
                    status
                )

                if not updated:
                    raise ValueError(f"Complaint ID{complaint_id} not found.")


                self.message_page(
                    "Status Updated Successfully!",
                    (
                        f"Complaint {complaint_id} status update "
                        f"requested to {status}. "
                        "Please check the Admin Portal to verify."
                    )
                )


            else:

                self.send_error(404, "Page not found")


        except ValueError as error:

            self.message_page(
                "Invalid Input",
                str(error),
                400
            )


        except Exception as error:

            traceback.print_exc()

            self.message_page(
                "Submission Error",
                str(error),
                500
            )


# ==========================================
# START CAMPUSPULSE WEB SERVER
# ==========================================

if __name__ == "__main__":

    initialize_database()

    server = HTTPServer(
        (HOST, PORT),
        CampusPulseHandler
    )

    print("===================================")
    print(" CAMPUSPULSE WEB APPLICATION")
    print("===================================")

    print("Server Started Successfully!")

    print("Homepage:  http://localhost:8000")
    print("Student:   http://localhost:8000/student")
    print("Admin:     http://localhost:8000/admin")
    print("Analytics: http://localhost:8000/analytics")

    print("===================================")

    try:

        server.serve_forever()

    except KeyboardInterrupt:

        print("\nCampusPulse Server Stopped.")

    finally:

        server.server_close()
