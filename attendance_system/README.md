# Attendance Shortage Alert System Using AI

AttendAI is a complete, full-stack predictive attendance tracking and shortage warning web application. Using standard machine learning classifiers, it models student attendance trends, alerts students who are predicted to fall below the 75% threshold in subsequent weeks, and logs simulated SMS/Email notifications.

## Project Structure

```
attendance_system/
│
├── backend/
│   ├── app.py             # Main Flask application & REST APIs
│   ├── db_init.py         # SQLite Schema creation & data seeding
│   ├── train_model.py     # Feature engineering & Scikit-learn Random Forest pipeline
│   └── test_api.py        # Integration test suite
│
├── database/
│   └── attendance.db      # SQLite database file (generated after init)
│
├── frontend/
│   └── mock_dashboard.html # Standalone UI mockup (run without backend)
│
├── models/
│   └── risk_predictor.pkl # Saved Scikit-learn Classifier (generated after training)
│
├── static/
│   ├── css/
│   │   └── style.css      # Shared glassmorphic styling
│   └── js/
│       └── app.js         # Shared API fetchers & utilities
│
├── templates/
│   ├── login.html         # Portal entry point (Admin / Faculty / Student switcher)
│   ├── admin.html         # Admin CRUD directory & reports exporter
│   ├── faculty.html       # Instructor portal for marking attendance
│   └── student.html       # Personal dashboard & AI risk assessment
│
├── requirements.txt       # Python libraries list
└── README.md              # Setup and guide
```

## Features

1. **AI Shortage Prediction**: Uses a `RandomForestClassifier` trained on historical class trends to predict the probability of attendance dropping below 75%.
2. **Glassmorphic Dashboards**: A premium design system with custom sliders, circular progress indicators, and responsive sidebars.
3. **Admin Controls**: CRUD operations on students, manual prediction triggers, and real-time dashboard statistic charts.
4. **Faculty Attendance Marking**: Easy-to-use toggle boards for class logs that automatically update the database.
5. **Student Portal**: Access to historical attendance metrics, AI risk assessments, and alert notification logs.
6. **Reporting & Exports**: One-click download of attendance registers formatted as PDF or Excel.

---

## Installation & Running Guide

### 1. Prerequisites
Ensure you have **Python 3.8+** installed on your system.

### 2. Set Up Project Workspace
Open your terminal (or VS Code terminal) in the directory:
`C:\Users\ACER\.gemini\antigravity\scratch\attendance_system`

### 3. Install Dependencies
Install all package requirements using `pip`:
```bash
pip install -r requirements.txt
```

### 4. Initialize Database and Train Model
Run the model training script. This script automatically checks if the database exists; if not, it calls the database initialization, generates a synthetic historical dataset, trains the Random Forest model, and updates the database with initial risk evaluations.
```bash
python backend/train_model.py
```

### 5. Run Flask Application
Start the development server:
```bash
python backend/app.py
```

### 6. View Web App
Open your browser and navigate to:
[http://127.0.0.1:5000](http://127.0.0.1:5000)

---

## Demo Login Credentials

For demonstration, use the following logins to test the respective dashboards:

| Role | Username | Password | Notes |
| :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `admin123` | Master control, CRUD, exports, manual prediction runs. |
| **Faculty** | `turing` | `password123` | Maps to "Dr. Alan Turing". Marks attendance for CS401. |
| **Faculty** | `curie` | `password123` | Maps to "Prof. Marie Curie". Marks attendance for PHYS201. |
| **Student** | `cs26001` | `password123` | Maps to "Aarav Mehta" (Low Risk / High Attendance). |
| **Student** | `cs26021` | `password123` | Maps to "Abhishek Mishra" (Medium Risk / Borderline). |
| **Student** | `cs26031` | `password123` | Maps to "Karan Johar" (High Risk / Low Attendance). |

---

## Running Integration Tests
To verify all APIs and models are set up correctly on your system, execute:
```bash
python backend/test_api.py
```
All tests should pass.
