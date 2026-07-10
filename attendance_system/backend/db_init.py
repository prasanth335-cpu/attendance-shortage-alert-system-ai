import sqlite3
import os
import random
from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash

# Paths
DB_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'database'))
DB_PATH = os.path.join(DB_DIR, 'attendance.db')

def init_database():
    if not os.path.exists(DB_DIR):
        os.makedirs(DB_DIR)
        print(f"Created database directory: {DB_DIR}")

    # Remove existing database if it exists to start fresh
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print("Removed existing database to start fresh.")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # Enable foreign keys
    cursor.execute("PRAGMA foreign_keys = ON;")

    # 1. Create Tables
    print("Creating tables...")
    
    # Students Table
    cursor.execute("""
    CREATE TABLE students (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        roll_number TEXT UNIQUE NOT NULL,
        email TEXT NOT NULL,
        phone TEXT NOT NULL,
        risk_level TEXT DEFAULT 'Low Risk',
        risk_explanation TEXT DEFAULT 'No immediate risk identified.'
    );
    """)

    # Faculty Table
    cursor.execute("""
    CREATE TABLE faculty (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT NOT NULL,
        department TEXT NOT NULL
    );
    """)

    # Subjects Table
    cursor.execute("""
    CREATE TABLE subjects (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        code TEXT UNIQUE NOT NULL,
        faculty_id INTEGER,
        FOREIGN KEY (faculty_id) REFERENCES faculty (id) ON DELETE SET NULL
    );
    """)

    # Attendance Table
    cursor.execute("""
    CREATE TABLE attendance (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        subject_id INTEGER NOT NULL,
        date TEXT NOT NULL,
        status TEXT NOT NULL CHECK(status IN ('Present', 'Absent')),
        FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE CASCADE,
        FOREIGN KEY (subject_id) REFERENCES subjects (id) ON DELETE CASCADE,
        UNIQUE(student_id, subject_id, date)
    );
    """)

    # Alerts Table
    cursor.execute("""
    CREATE TABLE alerts (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        student_id INTEGER NOT NULL,
        subject_id INTEGER NOT NULL,
        message TEXT NOT NULL,
        date_sent TEXT NOT NULL,
        type TEXT NOT NULL CHECK(type IN ('Email', 'SMS')),
        status TEXT DEFAULT 'Sent',
        FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE CASCADE,
        FOREIGN KEY (subject_id) REFERENCES subjects (id) ON DELETE CASCADE
    );
    """)

    # Users Table (Authentication)
    cursor.execute("""
    CREATE TABLE users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT NOT NULL CHECK(role IN ('Admin', 'Faculty', 'Student')),
        reference_id INTEGER, -- Links to student_id or faculty_id. Null for Admin.
        email TEXT NOT NULL
    );
    """)

    # 2. Insert Sample Faculty
    print("Inserting sample faculty...")
    faculties = [
        ("Dr. Alan Turing", "alan.turing@university.edu", "Computer Science"),
        ("Prof. Marie Curie", "marie.curie@university.edu", "Physics"),
        ("Dr. Grace Hopper", "grace.hopper@university.edu", "Information Technology"),
        ("Prof. Albert Einstein", "albert.einstein@university.edu", "Mathematics")
    ]
    cursor.executemany("INSERT INTO faculty (name, email, department) VALUES (?, ?, ?);", faculties)
    conn.commit()

    # Get faculty IDs
    cursor.execute("SELECT id, name FROM faculty;")
    fac_map = {row[1]: row[0] for row in cursor.fetchall()}

    # 3. Insert Sample Subjects
    print("Inserting sample subjects...")
    subjects = [
        ("Discrete Mathematics", "MATH301", fac_map["Prof. Albert Einstein"]),
        ("Quantum Mechanics", "PHYS201", fac_map["Prof. Marie Curie"]),
        ("Artificial Intelligence", "CS401", fac_map["Dr. Alan Turing"]),
        ("Web Development", "CS202", fac_map["Dr. Grace Hopper"])
    ]
    cursor.executemany("INSERT INTO subjects (name, code, faculty_id) VALUES (?, ?, ?);", subjects)
    conn.commit()

    # Get subject IDs
    cursor.execute("SELECT id FROM subjects;")
    subj_ids = [row[0] for row in cursor.fetchall()]

    # 4. Insert Sample Students
    print("Inserting sample students...")
    student_data = [
        # High attendance group (usually present)
        ("Aarav Mehta", "CS26001", "aarav.mehta@student.edu", "+919876543210", 0.92),
        ("Aditi Sharma", "CS26002", "aditi.sharma@student.edu", "+919876543211", 0.88),
        ("Amit Patel", "CS26003", "amit.patel@student.edu", "+919876543212", 0.95),
        ("Ananya Rao", "CS26004", "ananya.rao@student.edu", "+919876543213", 0.82),
        ("Arjun Nair", "CS26005", "arjun.nair@student.edu", "+919876543214", 0.90),
        ("Devendra Singh", "CS26006", "devendra.singh@student.edu", "+919876543215", 0.86),
        ("Diya Sen", "CS26007", "diya.sen@student.edu", "+919876543216", 0.94),
        ("Ishaan Joshi", "CS26008", "ishaan.joshi@student.edu", "+919876543217", 0.87),
        ("Kavya Gupta", "CS26009", "kavya.gupta@student.edu", "+919876543218", 0.91),
        ("Nikhil Reddy", "CS26010", "nikhil.reddy@student.edu", "+919876543219", 0.89),
        ("Pooja Verma", "CS26011", "pooja.verma@student.edu", "+919876543220", 0.93),
        ("Pranav Rao", "CS26012", "pranav.rao@student.edu", "+919876543221", 0.85),
        ("Rohan Das", "CS26013", "rohan.das@student.edu", "+919876543222", 0.96),
        ("Sanya Malhotra", "CS26014", "sanya.malhotra@student.edu", "+919876543223", 0.84),
        ("Siddharth Goel", "CS26015", "siddharth.goel@student.edu", "+919876543224", 0.90),
        ("Sneha Iyer", "CS26016", "sneha.iyer@student.edu", "+919876543225", 0.89),
        ("Tanvi Bhat", "CS26017", "tanvi.bhat@student.edu", "+919876543226", 0.91),
        ("Vikram Roy", "CS26018", "vikram.roy@student.edu", "+919876543227", 0.86),
        ("Yash Wardhan", "CS26019", "yash.wardhan@student.edu", "+919876543228", 0.93),
        ("Zoya Khan", "CS26020", "zoya.khan@student.edu", "+919876543229", 0.92),
        
        # Borderline attendance group (near 75%)
        ("Abhishek Mishra", "CS26021", "abhishek.mishra@student.edu", "+919876543230", 0.76),
        ("Bhavna Jha", "CS26022", "bhavna.jha@student.edu", "+919876543231", 0.74),
        ("Chirag Sethi", "CS26023", "chirag.sethi@student.edu", "+919876543232", 0.77),
        ("Divya Teja", "CS26024", "divya.teja@student.edu", "+919876543233", 0.73),
        ("Gaurav Kapoor", "CS26025", "gaurav.kapoor@student.edu", "+919876543234", 0.75),
        ("Harshini Murthy", "CS26026", "harshini.murthy@student.edu", "+919876543235", 0.78),
        ("Kunal Grover", "CS26027", "kunal.grover@student.edu", "+919876543236", 0.72),
        ("Meera Saxena", "CS26028", "meera.saxena@student.edu", "+919876543237", 0.76),
        ("Nehal Chawla", "CS26029", "nehal.chawla@student.edu", "+919876543238", 0.74),
        ("Rajesh Hegde", "CS26030", "rajesh.hedde@student.edu", "+919876543239", 0.77),

        # Low attendance group (under 75%)
        ("Karan Johar", "CS26031", "karan.johar@student.edu", "+919876543240", 0.62),
        ("Rahul Subramanian", "CS26032", "rahul.sub@student.edu", "+919876543241", 0.58),
        ("Preeti Simoes", "CS26033", "preeti.sim@student.edu", "+919876543242", 0.65),
        ("Varun Dhawan", "CS26034", "varun.dhawan@student.edu", "+919876543243", 0.50),
        ("Alia Bhatt", "CS26035", "alia.bhatt@student.edu", "+919876543244", 0.68),
        ("Sidharth Malhotra", "CS26036", "sid.mal@student.edu", "+919876543245", 0.61),
        ("Janhvi Kapoor", "CS26037", "janhvi.k@student.edu", "+919876543246", 0.54),
        ("Ishaan Khatter", "CS26038", "ishaan.k@student.edu", "+919876543247", 0.67),
        ("Sara Ali Khan", "CS26039", "sara.alik@student.edu", "+919876543248", 0.59),
        ("Kartik Aaryan", "CS26040", "kartik.a@student.edu", "+919876543249", 0.48)
    ]

    for name, roll, email, phone, target_prob in student_data:
        cursor.execute(
            "INSERT INTO students (name, roll_number, email, phone) VALUES (?, ?, ?, ?);",
            (name, roll, email, phone)
        )
    conn.commit()

    # Get student mapping
    cursor.execute("SELECT id, roll_number FROM students;")
    stud_ids = cursor.fetchall()

    # 5. Insert Users (Auth Table)
    print("Creating user credentials...")
    pw_hash = generate_password_hash("password123")
    
    # Insert Admin
    cursor.execute("INSERT INTO users (username, password_hash, role, reference_id, email) VALUES (?, ?, ?, ?, ?);",
                   ("admin", generate_password_hash("admin123"), "Admin", None, "admin@university.edu"))
    
    # Insert Faculty Users
    for fac_name, fac_id in fac_map.items():
        user_name = fac_name.split()[-1].lower()  # Last name as username
        cursor.execute("INSERT INTO users (username, password_hash, role, reference_id, email) VALUES (?, ?, ?, ?, ?);",
                       (user_name, pw_hash, "Faculty", fac_id, f"{user_name}@university.edu"))

    # Insert Student Users
    for sid, roll in stud_ids:
        user_name = roll.lower()  # Roll number as username
        cursor.execute("INSERT INTO users (username, password_hash, role, reference_id, email) VALUES (?, ?, ?, ?, ?);",
                       (user_name, pw_hash, "Student", sid, f"{user_name}@student.edu"))
    conn.commit()

    # 6. Generate Synthetic Attendance Data
    # Semester spans 12 weeks so far. 3 classes per week per subject.
    # Total classes per subject = 36.
    # Total attendance records = 40 students * 4 subjects * 36 dates = 5,760 records.
    print("Generating attendance data for the past 12 weeks...")
    
    start_date = datetime.strptime("2026-04-13", "%Y-%m-%d") # Start of semester
    dates = []
    
    # Generate 12 weeks of dates. For simplicity, class days are Monday, Wednesday, Friday
    for week in range(12):
        week_start = start_date + timedelta(weeks=week)
        dates.append((week_start + timedelta(days=0)).strftime("%Y-%m-%d"))  # Monday
        dates.append((week_start + timedelta(days=2)).strftime("%Y-%m-%d"))  # Wednesday
        dates.append((week_start + timedelta(days=4)).strftime("%Y-%m-%d"))  # Friday

    attendance_records = []
    for sid, roll in stud_ids:
        # Find the target probability for this student in our source data list
        target_prob = 0.85 # default
        for item in student_data:
            if item[1] == roll:
                target_prob = item[4]
                break

        for sub_id in subj_ids:
            # Add some variability per subject
            sub_prob = target_prob + random.uniform(-0.05, 0.05)
            sub_prob = max(0.1, min(0.99, sub_prob)) # clamp

            # We also simulate trends. Some borderline students start skipping more in weeks 9-12
            is_slacker = (target_prob >= 0.70 and target_prob <= 0.78) and random.choice([True, False])
            
            for idx, dt in enumerate(dates):
                # If student is a slacker, reduce attendance probability in recent weeks
                current_prob = sub_prob
                if is_slacker and idx >= 24: # Weeks 9-12
                    current_prob -= 0.15
                    current_prob = max(0.1, current_prob)

                status = "Present" if random.random() < current_prob else "Absent"
                attendance_records.append((sid, sub_id, dt, status))

    print(f"Saving {len(attendance_records)} attendance logs to database...")
    cursor.executemany(
        "INSERT OR IGNORE INTO attendance (student_id, subject_id, date, status) VALUES (?, ?, ?, ?);",
        attendance_records
    )
    conn.commit()

    # 7. Generate Initial Alerts
    # If student's overall attendance rate in any subject is currently below 75% in Week 12
    print("Generating initial warnings...")
    cursor.execute("""
        SELECT student_id, subject_id, 
               CAST(SUM(CASE WHEN status='Present' THEN 1 ELSE 0 END) AS REAL) / COUNT(*) * 100 as pct
        FROM attendance
        GROUP BY student_id, subject_id
    """)
    rows = cursor.fetchall()
    
    today_str = datetime.now().strftime("%Y-%m-%d")
    alerts_to_insert = []
    for sid, sub_id, pct in rows:
        if pct < 75.0:
            cursor.execute("SELECT name FROM subjects WHERE id = ?;", (sub_id,))
            sub_name = cursor.fetchone()[0]
            cursor.execute("SELECT name FROM students WHERE id = ?;", (sid,))
            stud_name = cursor.fetchone()[0]
            
            msg = f"Alert: Attendance for {stud_name} in {sub_name} has fallen to {pct:.1f}%, which is below the required 75%."
            alerts_to_insert.append((sid, sub_id, msg, today_str, random.choice(["Email", "SMS"])))
            
    cursor.executemany(
        "INSERT INTO alerts (student_id, subject_id, message, date_sent, type) VALUES (?, ?, ?, ?, ?);",
        alerts_to_insert
    )
    conn.commit()
    
    print(f"Database initialized successfully. Generated {len(alerts_to_insert)} initial alerts.")
    conn.close()

if __name__ == "__main__":
    init_database()
