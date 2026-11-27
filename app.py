
import os
import shutil
import uuid
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox, filedialog

from database import initialize_database
from complaint_manager import (
    register_complaint,
    get_all_complaints,
    update_complaint_status
)
from analytics import get_analytics_summary

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"

BUILDINGS = ["FET Block", "Core Block", "Aeronautical Block"]
CATEGORIES = [
    "Wi-Fi", "Electrical", "Plumbing", "Classroom",
    "Laboratory", "Cleanliness", "Other"
]


class CampusPulseApp:
    def __init__(self, root):
        self.root = root
        self.root.title("CampusPulse - Smart Campus Management")
        self.root.geometry("1180x790")
        self.root.minsize(900, 620)
        self.root.configure(bg="#F1F5F9")
        self.selected_image_path = None

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TNotebook", background="#F1F5F9")
        style.configure(
            "TNotebook.Tab",
            padding=[18, 10],
            font=("Arial", 10, "bold")
        )
        style.configure("Treeview.Heading", font=("Arial", 9, "bold"))
        style.configure("Treeview", rowheight=27, font=("Arial", 9))

        self.create_header()

        self.notebook = ttk.Notebook(root)
        self.notebook.pack(fill="both", expand=True, padx=15, pady=15)

        self.student_tab = ttk.Frame(self.notebook)
        self.admin_tab = ttk.Frame(self.notebook)
        self.analytics_tab = ttk.Frame(self.notebook)

        self.notebook.add(self.student_tab, text="Student Portal")
        self.notebook.add(self.admin_tab, text="Admin Dashboard")
        self.notebook.add(self.analytics_tab, text="Analytics Dashboard")

        self.create_student_portal()
        self.create_admin_dashboard()
        self.create_analytics_dashboard()

        self.root.bind_all("<MouseWheel>", self.handle_mousewheel)

    # ---------------------------------------------------------
    # HEADER
    # ---------------------------------------------------------

    def create_header(self):
        header = tk.Frame(self.root, bg="#123B64", height=100)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Label(
            header,
            text="CampusPulse",
            font=("Arial", 27, "bold"),
            fg="white",
            bg="#123B64"
        ).pack(pady=(15, 3))

        tk.Label(
            header,
            text="Smart Campus Problem Reporting System",
            font=("Arial", 11),
            fg="#DCEAF7",
            bg="#123B64"
        ).pack()

    # ---------------------------------------------------------
    # STUDENT PORTAL
    # ---------------------------------------------------------

    def create_student_portal(self):
        container = tk.Frame(self.student_tab, bg="#F1F5F9")
        container.pack(fill="both", expand=True, padx=10, pady=10)

        self.student_canvas = tk.Canvas(
            container,
            bg="#F1F5F9",
            highlightthickness=0
        )

        scrollbar = ttk.Scrollbar(
            container,
            orient="vertical",
            command=self.student_canvas.yview
        )

        self.student_canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        self.student_canvas.pack(side="left", fill="both", expand=True)

        self.form = tk.Frame(
            self.student_canvas,
            bg="white",
            padx=30,
            pady=25
        )

        self.form_window = self.student_canvas.create_window(
            (0, 0),
            window=self.form,
            anchor="nw"
        )

        self.form.bind("<Configure>", self.update_scroll_region)
        self.student_canvas.bind("<Configure>", self.resize_form)

        tk.Label(
            self.form,
            text="Report a Campus Problem",
            font=("Arial", 21, "bold"),
            fg="#123B64",
            bg="white"
        ).pack(anchor="w", pady=(0, 20))

        self.name_var = tk.StringVar()
        self.email_var = tk.StringVar()
        self.category_var = tk.StringVar(value="Wi-Fi")
        self.building_var = tk.StringVar(value=BUILDINGS[0])
        self.location_var = tk.StringVar()
        self.severity_var = tk.StringVar(value="3")
        self.affected_var = tk.StringVar(value="3")
        self.image_label_var = tk.StringVar(value="No image selected")

        self.add_field(self.form, "Student Name *", self.name_var)

        self.add_field(
            self.form,
            "Email Address (Optional)",
            self.email_var
        )

        self.add_dropdown(
            self.form,
            "Problem Category *",
            self.category_var,
            CATEGORIES
        )

        self.add_dropdown(
            self.form,
            "Building *",
            self.building_var,
            BUILDINGS
        )

        self.add_field(
            self.form,
            "Exact Location * (e.g. 2nd Floor, Room 204)",
            self.location_var
        )

        self.add_text_area(self.form, "Problem Description *")
        self.description_box = self.last_text_widget

        self.add_dropdown(
            self.form,
            "Severity (1-5) *",
            self.severity_var,
            ["1", "2", "3", "4", "5"]
        )

        self.add_dropdown(
            self.form,
            "People Affected (1-5) *",
            self.affected_var,
            ["1", "2", "3", "4", "5"]
        )

        tk.Label(
            self.form,
            text="Upload Problem Image (Optional)",
            bg="white",
            font=("Arial", 10, "bold")
        ).pack(anchor="w", pady=(5, 5))

        image_row = tk.Frame(self.form, bg="white")
        image_row.pack(fill="x", pady=(0, 15))

        tk.Button(
            image_row,
            text="CHOOSE IMAGE",
            command=self.choose_image,
            bg="#E2E8F0",
            fg="#123B64",
            font=("Arial", 9, "bold"),
            padx=12,
            pady=8,
            relief="flat",
            cursor="hand2"
        ).pack(side="left")

        tk.Label(
            image_row,
            textvariable=self.image_label_var,
            bg="white",
            fg="#64748B",
            font=("Arial", 9)
        ).pack(side="left", padx=10)

        self.add_text_area(
            self.form,
            "Feedback / Suggestions (Optional)"
        )
        self.feedback_box = self.last_text_widget

        tk.Button(
            self.form,
            text="SUBMIT COMPLAINT",
            command=self.submit_complaint,
            bg="#167D55",
            fg="white",
            font=("Arial", 12, "bold"),
            padx=20,
            pady=12,
            cursor="hand2",
            relief="flat"
        ).pack(anchor="w", pady=20)

        tk.Label(
            self.form,
            text="CampusPulse | Student Support System",
            bg="white",
            fg="#64748B",
            font=("Arial", 9)
        ).pack(pady=10)

    def add_field(self, parent, label, variable):
        tk.Label(
            parent,
            text=label,
            bg="white",
            font=("Arial", 10, "bold")
        ).pack(anchor="w", pady=(5, 5))

        tk.Entry(
            parent,
            textvariable=variable,
            font=("Arial", 11),
            relief="solid",
            bd=1
        ).pack(fill="x", ipady=7, pady=(0, 15))

    def add_dropdown(self, parent, label, variable, values):
        tk.Label(
            parent,
            text=label,
            bg="white",
            font=("Arial", 10, "bold")
        ).pack(anchor="w", pady=(5, 5))

        ttk.Combobox(
            parent,
            textvariable=variable,
            values=values,
            state="readonly",
            font=("Arial", 10)
        ).pack(fill="x", ipady=5, pady=(0, 15))

    def add_text_area(self, parent, label):
        tk.Label(
            parent,
            text=label,
            bg="white",
            font=("Arial", 10, "bold")
        ).pack(anchor="w", pady=(5, 5))

        text_widget = tk.Text(
            parent,
            height=4,
            font=("Arial", 11),
            relief="solid",
            bd=1,
            wrap="word"
        )

        text_widget.pack(fill="x", pady=(0, 15))
        self.last_text_widget = text_widget

    def choose_image(self):
        path = filedialog.askopenfilename(
            title="Choose a problem image",
            filetypes=[
                ("Image files", "*.jpg *.jpeg *.png"),
                ("JPEG files", "*.jpg *.jpeg"),
                ("PNG files", "*.png")
            ]
        )

        if path:
            self.selected_image_path = path
            self.image_label_var.set(Path(path).name)

    def save_uploaded_image(self):
        if not self.selected_image_path:
            return None

        source = Path(self.selected_image_path)

        if not source.exists():
            raise ValueError("The selected image could not be found.")

        extension = source.suffix.lower()

        if extension not in {".jpg", ".jpeg", ".png"}:
            raise ValueError("Please select a JPG, JPEG or PNG image.")

        UPLOAD_DIR.mkdir(exist_ok=True)

        destination = UPLOAD_DIR / f"{uuid.uuid4().hex}{extension}"

        shutil.copy2(source, destination)

        return str(destination)

    def update_scroll_region(self, event=None):
        self.student_canvas.configure(
            scrollregion=self.student_canvas.bbox("all")
        )

    def resize_form(self, event):
        self.student_canvas.itemconfigure(
            self.form_window,
            width=event.width
        )

    def handle_mousewheel(self, event):
        selected_tab = self.notebook.select()

        if selected_tab == str(self.student_tab):
            self.student_canvas.yview_scroll(
                int(-event.delta / 120),
                "units"
            )

        elif selected_tab == str(self.analytics_tab):
            self.analytics_canvas.yview_scroll(
                int(-event.delta / 120),
                "units"
            )

    def submit_complaint(self):
        try:
            if not self.name_var.get().strip():
                messagebox.showwarning(
                    "Missing Information",
                    "Please enter your name."
                )
                return

            if not self.location_var.get().strip():
                messagebox.showwarning(
                    "Missing Information",
                    "Please enter the exact location."
                )
                return

            description = self.description_box.get(
                "1.0", "end"
            ).strip()

            if len(description) < 5:
                messagebox.showwarning(
                    "Missing Information",
                    "Please describe the problem in at least 5 characters."
                )
                return

            image_path = self.save_uploaded_image()

            complaint_id, priority, department = register_complaint(
                student_name=self.name_var.get(),
                email=self.email_var.get(),
                category=self.category_var.get(),
                building=self.building_var.get(),
                location=self.location_var.get(),
                description=description,
                severity=int(self.severity_var.get()),
                affected_people=int(self.affected_var.get()),
                image_path=image_path,
                feedback=self.feedback_box.get(
                    "1.0", "end"
                ).strip()
            )

            messagebox.showinfo(
                "Complaint Registered",
                f"Complaint submitted successfully!\n\n"
                f"Complaint ID: {complaint_id}\n"
                f"Priority: {priority}\n"
                f"Department: {department}"
            )

            self.name_var.set("")
            self.email_var.set("")
            self.category_var.set("Wi-Fi")
            self.building_var.set(BUILDINGS[0])
            self.location_var.set("")
            self.severity_var.set("3")
            self.affected_var.set("3")

            self.description_box.delete("1.0", "end")
            self.feedback_box.delete("1.0", "end")

            self.selected_image_path = None
            self.image_label_var.set("No image selected")

            self.refresh_complaints()
            self.refresh_analytics()

        except (ValueError, TypeError) as error:
            messagebox.showerror("Invalid Input", str(error))

        except Exception as error:
            messagebox.showerror("Application Error", str(error))

    # ---------------------------------------------------------
    # ADMIN DASHBOARD
    # ---------------------------------------------------------

    def create_admin_dashboard(self):
        frame = tk.Frame(
            self.admin_tab,
            bg="white",
            padx=20,
            pady=20
        )

        frame.pack(fill="both", expand=True, padx=15, pady=15)

        tk.Label(
            frame,
            text="Admin Dashboard",
            font=("Arial", 21, "bold"),
            fg="#123B64",
            bg="white"
        ).pack(anchor="w", pady=8)

        tk.Label(
            frame,
            text="View and manage campus complaints",
            font=("Arial", 10),
            fg="#64748B",
            bg="white"
        ).pack(anchor="w", pady=5)

        controls = tk.Frame(frame, bg="white")
        controls.pack(fill="x", pady=12)

        self.status_var = tk.StringVar(value="In Progress")

        ttk.Combobox(
            controls,
            textvariable=self.status_var,
            values=["Pending", "In Progress", "Resolved"],
            state="readonly",
            width=16
        ).pack(side="left", padx=5)

        self.action_button(
            controls, "UPDATE STATUS", self.change_status, "#123B64"
        )

        self.action_button(
            controls, "VIEW DETAILS", self.view_details, "#475569"
        )

        self.action_button(
            controls, "VIEW IMAGE", self.view_image, "#7C3AED"
        )

        self.action_button(
            controls, "REFRESH", self.refresh_complaints, "#167D55"
        )

        columns = (
            "ID", "Student", "Building", "Location",
            "Category", "Priority", "Department", "Status"
        )

        table_frame = tk.Frame(frame, bg="white")
        table_frame.pack(fill="both", expand=True)

        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            height=13
        )

        widths = {
            "ID": 125,
            "Student": 105,
            "Building": 130,
            "Location": 150,
            "Category": 100,
            "Priority": 85,
            "Department": 145,
            "Status": 100
        }

        for column in columns:
            self.tree.heading(column, text=column)
            self.tree.column(
                column,
                width=widths[column],
                anchor="center"
            )

        y_scroll = ttk.Scrollbar(
            table_frame,
            orient="vertical",
            command=self.tree.yview
        )

        x_scroll = ttk.Scrollbar(
            frame,
            orient="horizontal",
            command=self.tree.xview
        )

        self.tree.configure(
            yscrollcommand=y_scroll.set,
            xscrollcommand=x_scroll.set
        )

        self.tree.pack(side="top", fill="both", expand=True)
        y_scroll.pack(side="right", fill="y")
        x_scroll.pack(fill="x")

        self.refresh_complaints()

    def action_button(self, parent, text, command, color):
        tk.Button(
            parent,
            text=text,
            command=command,
            bg=color,
            fg="white",
            font=("Arial", 9, "bold"),
            padx=10,
            pady=8,
            relief="flat",
            cursor="hand2"
        ).pack(side="left", padx=4)

    def get_selected_complaint(self):
        selected = self.tree.selection()

        if not selected:
            messagebox.showwarning(
                "Select Complaint",
                "Please select a complaint first."
            )
            return None

        complaint_id = selected[0]

        for complaint in get_all_complaints():
            if complaint["complaint_id"] == complaint_id:
                return complaint

        messagebox.showerror(
            "Not Found",
            "Complaint could not be found."
        )

        return None

    def refresh_complaints(self):
        if not hasattr(self, "tree"):
            return

        for item in self.tree.get_children():
            self.tree.delete(item)

        for complaint in get_all_complaints():
            self.tree.insert(
                "",
                "end",
                iid=complaint["complaint_id"],
                values=(
                    complaint["complaint_id"],
                    complaint["student_name"],
                    complaint.get("building") or "—",
                    complaint["location"],
                    complaint["category"],
                    complaint["priority"],
                    complaint["department"],
                    complaint["status"]
                )
            )

    def change_status(self):
        complaint = self.get_selected_complaint()

        if not complaint:
            return

        try:
            updated = update_complaint_status(
                complaint["complaint_id"],
                self.status_var.get()
            )

            if updated:
                messagebox.showinfo(
                    "Status Updated",
                    "Complaint status updated successfully!"
                )

                self.refresh_complaints()
                self.refresh_analytics()

            else:
                messagebox.showwarning(
                    "Not Found",
                    "Complaint could not be found."
                )

        except Exception as error:
            messagebox.showerror("Update Error", str(error))

    def view_details(self):
        complaint = self.get_selected_complaint()

        if not complaint:
            return

        details = tk.Toplevel(self.root)

        details.title(
            f"Complaint Details - {complaint['complaint_id']}"
        )

        details.geometry("620x650")
        details.configure(bg="white")

        content = tk.Frame(
            details,
            bg="white",
            padx=22,
            pady=18
        )

        content.pack(fill="both", expand=True)

        tk.Label(
            content,
            text="Complaint Details",
            font=("Arial", 18, "bold"),
            fg="#123B64",
            bg="white"
        ).pack(anchor="w", pady=(0, 12))

        fields = [
            ("Complaint ID", complaint["complaint_id"]),
            ("Student", complaint["student_name"]),
            ("Email", complaint.get("email") or "Not provided"),
            ("Building", complaint.get("building") or "Not specified"),
            ("Exact Location", complaint["location"]),
            ("Category", complaint["category"]),
            ("Priority", complaint["priority"]),
            ("Department", complaint["department"]),
            ("Status", complaint["status"]),
            ("Severity", str(complaint["severity"])),
            ("People Affected", str(complaint["affected_people"])),
            ("Created At", complaint["created_at"])
        ]

        for label, value in fields:
            tk.Label(
                content,
                text=f"{label}: {value}",
                font=("Arial", 10),
                bg="white",
                anchor="w",
                justify="left",
                wraplength=560
            ).pack(fill="x", pady=3)

        tk.Label(
            content,
            text="Description",
            font=("Arial", 10, "bold"),
            bg="white"
        ).pack(anchor="w", pady=(12, 3))

        description = tk.Text(
            content,
            height=4,
            wrap="word"
        )

        description.pack(fill="x")
        description.insert("1.0", complaint["description"])
        description.configure(state="disabled")

        tk.Label(
            content,
            text="Student Feedback",
            font=("Arial", 10, "bold"),
            bg="white"
        ).pack(anchor="w", pady=(12, 3))

        feedback = tk.Text(
            content,
            height=3,
            wrap="word"
        )

        feedback.pack(fill="x")

        feedback.insert(
            "1.0",
            complaint.get("feedback") or "No feedback provided."
        )

        feedback.configure(state="disabled")

        tk.Button(
            content,
            text="CLOSE",
            command=details.destroy,
            bg="#123B64",
            fg="white",
            padx=18,
            pady=7,
            relief="flat"
        ).pack(anchor="e", pady=12)

    def view_image(self):
        complaint = self.get_selected_complaint()

        if not complaint:
            return

        image_path = complaint.get("image_path")

        if not image_path:
            messagebox.showinfo(
                "No Image",
                "No image was uploaded for this complaint."
            )
            return

        image_file = Path(image_path)

        if not image_file.is_absolute():
            image_file = BASE_DIR / image_file

        if not image_file.exists():
            messagebox.showerror(
                "Image Not Found",
                "The saved image file could not be found."
            )
            return

        try:
            os.startfile(str(image_file))

        except Exception as error:
            messagebox.showerror(
                "Unable to Open Image",
                str(error)
            )

    # ---------------------------------------------------------
    # ANALYTICS DASHBOARD
    # ---------------------------------------------------------

    def create_analytics_dashboard(self):
        outer_frame = tk.Frame(
            self.analytics_tab,
            bg="#F1F5F9"
        )

        outer_frame.pack(
            fill="both",
            expand=True,
            padx=10,
            pady=10
        )

        self.analytics_canvas = tk.Canvas(
            outer_frame,
            bg="#F1F5F9",
            highlightthickness=0
        )

        scrollbar = ttk.Scrollbar(
            outer_frame,
            orient="vertical",
            command=self.analytics_canvas.yview
        )

        self.analytics_canvas.configure(
            yscrollcommand=scrollbar.set
        )

        scrollbar.pack(side="right", fill="y")
        self.analytics_canvas.pack(
            side="left",
            fill="both",
            expand=True
        )

        self.analytics_content = tk.Frame(
            self.analytics_canvas,
            bg="#F1F5F9",
            padx=15,
            pady=15
        )

        self.analytics_window = self.analytics_canvas.create_window(
            (0, 0),
            window=self.analytics_content,
            anchor="nw"
        )

        self.analytics_content.bind(
            "<Configure>",
            self.update_analytics_scroll
        )

        self.analytics_canvas.bind(
            "<Configure>",
            self.resize_analytics_content
        )

        # Dashboard heading

        heading_row = tk.Frame(
            self.analytics_content,
            bg="#F1F5F9"
        )

        heading_row.pack(fill="x", pady=(0, 15))

        heading_text = tk.Frame(
            heading_row,
            bg="#F1F5F9"
        )

        heading_text.pack(side="left")

        tk.Label(
            heading_text,
            text="Admin Analytics Dashboard",
            font=("Arial", 21, "bold"),
            fg="#123B64",
            bg="#F1F5F9"
        ).pack(anchor="w")

        tk.Label(
            heading_text,
            text="Insights and statistics of campus complaints",
            font=("Arial", 10),
            fg="#64748B",
            bg="#F1F5F9"
        ).pack(anchor="w", pady=(3, 0))

        tk.Button(
            heading_row,
            text="REFRESH ANALYTICS",
            command=self.refresh_analytics,
            bg="#167D55",
            fg="white",
            font=("Arial", 9, "bold"),
            padx=14,
            pady=10,
            relief="flat",
            cursor="hand2"
        ).pack(side="right", padx=5)

        # KPI cards

        cards_frame = tk.Frame(
            self.analytics_content,
            bg="#F1F5F9"
        )

        cards_frame.pack(fill="x", pady=(0, 18))

        self.analytics_vars = {
            "total": tk.StringVar(value="0"),
            "pending": tk.StringVar(value="0"),
            "in_progress": tk.StringVar(value="0"),
            "resolved": tk.StringVar(value="0"),
            "resolution_rate": tk.StringVar(value="0%")
        }

        card_details = [
            ("Total Complaints", "total", "#123B64"),
            ("Pending", "pending", "#D97706"),
            ("In Progress", "in_progress", "#2563EB"),
            ("Resolved", "resolved", "#167D55"),
            ("Resolution Rate", "resolution_rate", "#7C3AED")
        ]

        for index, (title, key, color) in enumerate(card_details):
            card = tk.Frame(
                cards_frame,
                bg="white",
                padx=12,
                pady=15,
                highlightbackground="#E2E8F0",
                highlightthickness=1
            )

            card.grid(
                row=0,
                column=index,
                sticky="nsew",
                padx=5,
                pady=5
            )

            cards_frame.grid_columnconfigure(index, weight=1)

            tk.Label(
                card,
                text=title,
                font=("Arial", 9, "bold"),
                fg="#64748B",
                bg="white"
            ).pack(anchor="w")

            tk.Label(
                card,
                textvariable=self.analytics_vars[key],
                font=("Arial", 23, "bold"),
                fg=color,
                bg="white"
            ).pack(anchor="w", pady=(8, 0))

        # Charts area

        charts_frame = tk.Frame(
            self.analytics_content,
            bg="#F1F5F9"
        )

        charts_frame.pack(fill="both", expand=True)

        charts_frame.grid_columnconfigure(0, weight=1)
        charts_frame.grid_columnconfigure(1, weight=1)

        self.chart_canvases = {}

        chart_definitions = [
            ("Building-wise Complaints", "building", 0, 0),
            ("Category-wise Complaints", "category", 0, 1),
            ("Priority Distribution", "priority", 1, 0),
            ("Status Distribution", "status", 1, 1)
        ]

        for title, key, row, column in chart_definitions:
            chart_card = tk.Frame(
                charts_frame,
                bg="white",
                padx=12,
                pady=12,
                highlightbackground="#E2E8F0",
                highlightthickness=1
            )

            chart_card.grid(
                row=row,
                column=column,
                sticky="nsew",
                padx=6,
                pady=6
            )

            tk.Label(
                chart_card,
                text=title,
                font=("Arial", 12, "bold"),
                fg="#123B64",
                bg="white"
            ).pack(anchor="w", pady=(0, 8))

            chart = tk.Canvas(
                chart_card,
                width=470,
                height=250,
                bg="white",
                highlightthickness=0
            )

            chart.pack(fill="both", expand=True)

            self.chart_canvases[key] = chart

        self.refresh_analytics()

    def update_analytics_scroll(self, event=None):
        self.analytics_canvas.configure(
            scrollregion=self.analytics_canvas.bbox("all")
        )

    def resize_analytics_content(self, event):
        self.analytics_canvas.itemconfigure(
            self.analytics_window,
            width=event.width
        )

    def draw_bar_chart(self, canvas, data):
        canvas.delete("all")

        width = max(canvas.winfo_width(), 420)
        height = max(canvas.winfo_height(), 250)

        left_margin = 125
        right_margin = 35
        top_margin = 20
        bottom_margin = 25

        chart_width = width - left_margin - right_margin
        chart_height = height - top_margin - bottom_margin

        if not data:
            canvas.create_text(
                width / 2,
                height / 2,
                text="No complaint data available",
                fill="#94A3B8",
                font=("Arial", 11)
            )
            return

        items = sorted(
            data.items(),
            key=lambda item: item[1],
            reverse=True
        )

        maximum = max(data.values()) if data else 1
        maximum = max(maximum, 1)

        row_height = chart_height / max(len(items), 1)
        bar_height = min(24, row_height * 0.58)

        for index, (label, value) in enumerate(items):
            center_y = (
                top_margin
                + index * row_height
                + row_height / 2
            )

            display_label = str(label)

            if len(display_label) > 17:
                display_label = display_label[:15] + ".."

            canvas.create_text(
                left_margin - 10,
                center_y,
                text=display_label,
                anchor="e",
                fill="#475569",
                font=("Arial", 9)
            )

            bar_length = (value / maximum) * chart_width

            canvas.create_rectangle(
                left_margin,
                center_y - bar_height / 2,
                left_margin + bar_length,
                center_y + bar_height / 2,
                fill="#3B82F6",
                outline=""
            )

            canvas.create_text(
                min(left_margin + bar_length + 18, width - 15),
                center_y,
                text=str(value),
                anchor="w",
                fill="#123B64",
                font=("Arial", 9, "bold")
            )

        canvas.create_line(
            left_margin,
            top_margin,
            left_margin,
            height - bottom_margin,
            fill="#CBD5E1"
        )

    def refresh_analytics(self):
        if not hasattr(self, "chart_canvases"):
            return

        try:
            complaints = get_all_complaints()
            summary = get_analytics_summary(complaints)

            self.analytics_vars["total"].set(
                str(summary["total"])
            )

            self.analytics_vars["pending"].set(
                str(summary["pending"])
            )

            self.analytics_vars["in_progress"].set(
                str(summary["in_progress"])
            )

            self.analytics_vars["resolved"].set(
                str(summary["resolved"])
            )

            self.analytics_vars["resolution_rate"].set(
                f"{summary['resolution_rate']}%"
            )

            self.draw_bar_chart(
                self.chart_canvases["building"],
                summary["building_counts"]
            )

            self.draw_bar_chart(
                self.chart_canvases["category"],
                summary["category_counts"]
            )

            self.draw_bar_chart(
                self.chart_canvases["priority"],
                summary["priority_counts"]
            )

            self.draw_bar_chart(
                self.chart_canvases["status"],
                summary["status_counts"]
            )

        except Exception as error:
            messagebox.showerror(
                "Analytics Error",
                f"Could not load analytics:\n{error}"
            )


# -------------------------------------------------------------
# APPLICATION ENTRY POINT
# -------------------------------------------------------------

if __name__ == "__main__":
    initialize_database()

    root = tk.Tk()
    app = CampusPulseApp(root)

    root.mainloop()

