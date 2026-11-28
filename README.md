CampusPulse – Smart Campus Problem Reporting System

CampusPulse is a Python-based desktop application designed to make campus problem reporting and management easier.

Students can report campus-related issues, while administrators can manage complaints, update their status and monitor complaint statistics through an analytics dashboard.

Features

Student Portal

- Submit campus complaints.
- Select complaint category and building.
- Enter the exact problem location and description.
- Select severity and affected people.
- Upload supporting images.
- Submit optional feedback.

Admin Dashboard

- View submitted complaints.
- View complaint details.
- Update complaint status.
- View uploaded complaint images.
- Refresh complaint records.

Analytics Dashboard

- View total complaints.
- Monitor pending, in-progress and resolved complaints.
- View resolution rate.
- Analyze complaints by building, category, priority and status.

Technologies Used

- Python
- Tkinter – Graphical User Interface
- SQLite – Database Management
- Python Standard Library

Project Structure

CampusPulse/
├── app.py
├── database.py
├── complaint_manager.py
├── priority_engine.py
├── analytics.py
├── verify_db.py
├── uploads/
├── README.md
└── requirements.txt


Installation and Setup

1. Install Python 3.14 or a compatible newer version on your computer.
2. Clone or download this repository.
3. Open the project folder in VS Code or a terminal.
4. Run the application:

python app.py

The SQLite database is initialized by the application when required.

How It Works

1. Students submit complaints through the Student Portal.
2. Complaint information is stored in the SQLite database.
3. Administrators review complaints and update their status.
4. The Analytics Dashboard displays complaint statistics.

Project Purpose

The purpose of CampusPulse is to provide a simple and organized way to report campus problems, improve complaint tracking and support better campus maintenance.

Developed As

An academic project for Introduction to Problem Solving.

---

CampusPulse – Making Campus Problem Reporting Smarter.



## Project Screenshots

### 1. Analytics Dashboard

![Analytics Dashboard](screenshots/Screenshot%202026-11-27%20204319.png)

### 2. Analytics Dashboard

![Analytics Dashboard](screenshots/Screenshot%202026-11-27%20204442.png)

### 3. Admin Dashboard

![Admin Dashboard](screenshots/Screenshot%202026-11-27%20204502.png)

### 4. Student Portal

![Student Portal](screenshots/Screenshot%202026-11-27%20204526.png)

### 5. Student Portal

![Student Portal](screenshots/Screenshot%202026-11-27%20204553.png)

### 6. Student Portal

![Student Portal](screenshots/Screenshot%202026-11-27%20204609.png)
