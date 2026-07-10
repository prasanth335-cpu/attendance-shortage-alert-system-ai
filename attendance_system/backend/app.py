import sqlite3
import os
import io
from datetime import datetime
from flask import Flask, request, jsonify, render_template, session, redirect, url_for, send_file
from werkzeug.security import generate_password_hash, check_password_hash

# Report libraries
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

# ML helper function
from train_model import update_student_risks_in_db

app = Flask(
    __name__,
    template_folder=os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'templates')),
    static_folder=os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'static'))
)
app.secret_key = "attendance_secret_key_12345"

DB_PATH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'database', 'attendance.db'))

def get_db_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # Enable foreign keys
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

# Helper to check session authentication
def check_auth(required_roles=None):
    if 'user_id' not in session:
        return False
    if required_roles and session.get('role') not in required_roles:
        return False
    return True

# ----------------- PAGE ROUTES -----------------

@app.route('/')
def login_page():
    if 'user_id' in session:
        role = session.get('role')
        if role == 'Admin':
            return redirect(url_for('admin_page'))
        elif role == 'Faculty':
            return redirect(url_for('faculty_page'))
        elif role == 'Student':
            return redirect(url_for('student_page'))
    return render_template('login.html')

@app.route('/admin')
def admin_page():
    if not check_auth(['Admin']):
        return redirect(url_for('login_page'))
    return render_template('admin.html')

@app.route('/faculty')
def faculty_page():
    if not check_auth(['Faculty']):
        return redirect(url_for('login_page'))
    return render_template('faculty.html')

@app.route('/student')
def student_page():
    if not check_auth(['Student']):
        return redirect(url_for('login_page'))
    return render_template('student.html')


# ----------------- API AUTHENTICATION -----------------

@app.route('/api/auth/login', methods=['POST'])
def api_login():
    data = request.json or {}
    username = data.get('username')
    password = data.get('password')
    role = data.get('role')

    if not username or not password or not role:
        return jsonify({"success": False, "message": "All fields are required"}), 400

    conn = get_db_connection()
    user = conn.execute(
        "SELECT * FROM users WHERE username = ? AND role = ?;", (username, role)
    ).fetchone()
    conn.close()

    if user and check_password_hash(user['password_hash'], password):
        session['user_id'] = user['id']
        session['username'] = user['username']
        session['role'] = user['role']
        session['reference_id'] = user['reference_id']
        session['email'] = user['email']
        return jsonify({
            "success": True, 
            "role": user['role'], 
            "reference_id": user['reference_id'],
            "username": user['username']
        })
    
    return jsonify({"success": False, "message": "Invalid username, password, or role selection."}), 401

@app.route('/api/auth/logout', methods=['POST'])
def api_logout():
    session.clear()
    return jsonify({"success": True, "message": "Logged out successfully"})

@app.route('/api/auth/session', methods=['GET'])
def api_session():
    if 'user_id' in session:
        return jsonify({
            "logged_in": True,
            "username": session.get('username'),
            "role": session.get('role'),
            "reference_id": session.get('reference_id')
        })
    return jsonify({"logged_in": False}), 401


# ----------------- API DASHBOARD STATS -----------------

@app.route('/api/dashboard/stats', methods=['GET'])
def get_dashboard_stats():
    if not check_auth(['Admin', 'Faculty']):
        return jsonify({"message": "Unauthorized"}), 403

    conn = get_db_connection()
    
    # Counts
    total_students = conn.execute("SELECT COUNT(*) FROM students;").fetchone()[0]
    total_faculty = conn.execute("SELECT COUNT(*) FROM faculty;").fetchone()[0]
    
    # Risks
    high_risk = conn.execute("SELECT COUNT(*) FROM students WHERE risk_level = 'High Risk';").fetchone()[0]
    medium_risk = conn.execute("SELECT COUNT(*) FROM students WHERE risk_level = 'Medium Risk';").fetchone()[0]
    low_risk = conn.execute("SELECT COUNT(*) FROM students WHERE risk_level = 'Low Risk';").fetchone()[0]

    # Overall Attendance %
    cursor = conn.execute("SELECT status, COUNT(*) as cnt FROM attendance GROUP BY status;")
    status_counts = {row['status']: row['cnt'] for row in cursor.fetchall()}
    
    present_cnt = status_counts.get('Present', 0)
    absent_cnt = status_counts.get('Absent', 0)
    total_att = present_cnt + absent_cnt
    overall_att_pct = (present_cnt / total_att * 100) if total_att > 0 else 0.0

    conn.close()

    return jsonify({
        "total_students": total_students,
        "total_faculty": total_faculty,
        "overall_attendance_pct": round(overall_att_pct, 1),
        "risk_stats": {
            "high": high_risk,
            "medium": medium_risk,
            "low": low_risk
        }
    })


# ----------------- API STUDENTS (CRUD) -----------------

@app.route('/api/students', methods=['GET'])
def list_students():
    if not check_auth(['Admin', 'Faculty']):
        return jsonify({"message": "Unauthorized"}), 403

    search = request.args.get('search', '').strip()
    risk_level = request.args.get('risk_level', '').strip()

    conn = get_db_connection()
    query = "SELECT * FROM students WHERE 1=1"
    params = []

    if search:
        query += " AND (name LIKE ? OR roll_number LIKE ? OR email LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%", f"%{search}%"])

    if risk_level:
        query += " AND risk_level = ?"
        params.append(risk_level)

    query += " ORDER BY name ASC;"
    students = conn.execute(query, params).fetchall()
    
    # Calculate each student's current overall attendance percentage
    student_list = []
    for s in students:
        att = conn.execute("""
            SELECT status, COUNT(*) as count FROM attendance 
            WHERE student_id = ? GROUP BY status;
        """, (s['id'],)).fetchall()
        
        counts = {row['status']: row['count'] for row in att}
        total = sum(counts.values())
        present = counts.get('Present', 0)
        pct = (present / total * 100) if total > 0 else 100.0 # default to 100% if no records yet

        student_list.append({
            "id": s['id'],
            "name": s['name'],
            "roll_number": s['roll_number'],
            "email": s['email'],
            "phone": s['phone'],
            "risk_level": s['risk_level'],
            "risk_explanation": s['risk_explanation'],
            "attendance_pct": round(pct, 1)
        })

    conn.close()
    return jsonify(student_list)

@app.route('/api/students', methods=['POST'])
def add_student():
    if not check_auth(['Admin']):
        return jsonify({"message": "Admin privileges required"}), 403

    data = request.json or {}
    name = data.get('name')
    roll_number = data.get('roll_number')
    email = data.get('email')
    phone = data.get('phone')

    if not name or not roll_number or not email or not phone:
        return jsonify({"success": False, "message": "All fields are required"}), 400

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        # 1. Insert into students table
        cursor.execute(
            "INSERT INTO students (name, roll_number, email, phone) VALUES (?, ?, ?, ?);",
            (name, roll_number, email, phone)
        )
        student_id = cursor.lastrowid

        # 2. Automatically create login credentials in users table
        # Default username is roll number, default password is password123
        username = roll_number.lower()
        password_hash = generate_password_hash("password123")
        cursor.execute(
            "INSERT INTO users (username, password_hash, role, reference_id, email) VALUES (?, ?, ?, ?, ?);",
            (username, password_hash, "Student", student_id, email)
        )
        
        conn.commit()
        conn.close()
        return jsonify({"success": True, "message": "Student created successfully.", "student_id": student_id})
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"success": False, "message": "Roll number or username already exists."}), 400

@app.route('/api/students/<int:id>', methods=['GET'])
def get_student(id):
    if not check_auth(['Admin', 'Faculty', 'Student']):
        return jsonify({"message": "Unauthorized"}), 403

    # Students can only query themselves
    if session.get('role') == 'Student' and session.get('reference_id') != id:
        return jsonify({"message": "Forbidden"}), 403

    conn = get_db_connection()
    student = conn.execute("SELECT * FROM students WHERE id = ?;", (id,)).fetchone()
    conn.close()

    if not student:
        return jsonify({"success": False, "message": "Student not found."}), 404

    return jsonify(dict(student))

@app.route('/api/students/<int:id>', methods=['PUT'])
def edit_student(id):
    if not check_auth(['Admin']):
        return jsonify({"message": "Admin privileges required"}), 403

    data = request.json or {}
    name = data.get('name')
    roll_number = data.get('roll_number')
    email = data.get('email')
    phone = data.get('phone')

    if not name or not roll_number or not email or not phone:
        return jsonify({"success": False, "message": "All fields are required"}), 400

    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        # 1. Update students table
        cursor.execute("""
            UPDATE students 
            SET name = ?, roll_number = ?, email = ?, phone = ?
            WHERE id = ?;
        """, (name, roll_number, email, phone, id))

        # 2. Update username and email in users table
        cursor.execute("""
            UPDATE users 
            SET username = ?, email = ?
            WHERE role = 'Student' AND reference_id = ?;
        """, (roll_number.lower(), email, id))

        conn.commit()
        conn.close()
        return jsonify({"success": True, "message": "Student updated successfully."})
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"success": False, "message": "Roll number already exists."}), 400

@app.route('/api/students/<int:id>', methods=['DELETE'])
def delete_student(id):
    if not check_auth(['Admin']):
        return jsonify({"message": "Admin privileges required"}), 403

    conn = get_db_connection()
    cursor = conn.cursor()
    # Delete student (foreign key cascade deletes attendance, alerts, and we manually delete the user login profile)
    cursor.execute("DELETE FROM students WHERE id = ?;", (id,))
    cursor.execute("DELETE FROM users WHERE role = 'Student' AND reference_id = ?;", (id,))
    conn.commit()
    conn.close()
    
    return jsonify({"success": True, "message": "Student and user profile deleted successfully."})


# ----------------- API FACULTY & SUBJECTS -----------------

@app.route('/api/faculty', methods=['GET'])
def list_faculty():
    if not check_auth(['Admin']):
        return jsonify({"message": "Unauthorized"}), 403
    conn = get_db_connection()
    faculty = conn.execute("SELECT * FROM faculty ORDER BY name ASC;").fetchall()
    conn.close()
    return jsonify([dict(f) for f in faculty])

@app.route('/api/subjects', methods=['GET'])
def list_subjects():
    if not check_auth(['Admin', 'Faculty', 'Student']):
        return jsonify({"message": "Unauthorized"}), 403

    conn = get_db_connection()
    # If faculty is logged in, filter subjects they teach
    if session.get('role') == 'Faculty':
        subjects = conn.execute("""
            SELECT s.*, f.name as faculty_name 
            FROM subjects s 
            LEFT JOIN faculty f ON s.faculty_id = f.id
            WHERE s.faculty_id = ?;
        """, (session.get('reference_id'),)).fetchall()
    else:
        subjects = conn.execute("""
            SELECT s.*, f.name as faculty_name 
            FROM subjects s 
            LEFT JOIN faculty f ON s.faculty_id = f.id;
        """).fetchall()
    conn.close()
    return jsonify([dict(s) for s in subjects])


# ----------------- API ATTENDANCE & PREDICTION -----------------

@app.route('/api/attendance', methods=['GET'])
def list_attendance():
    if not check_auth(['Admin', 'Faculty', 'Student']):
        return jsonify({"message": "Unauthorized"}), 403

    student_id = request.args.get('student_id')
    subject_id = request.args.get('subject_id')
    date = request.args.get('date')

    conn = get_db_connection()
    query = """
        SELECT a.id, a.date, a.status, s.name as student_name, s.roll_number, sub.name as subject_name
        FROM attendance a
        JOIN students s ON a.student_id = s.id
        JOIN subjects sub ON a.subject_id = sub.id
        WHERE 1=1
    """
    params = []

    if session.get('role') == 'Student':
        query += " AND a.student_id = ?"
        params.append(session.get('reference_id'))
    elif student_id:
        query += " AND a.student_id = ?"
        params.append(student_id)

    if subject_id:
        query += " AND a.subject_id = ?"
        params.append(subject_id)

    if date:
        query += " AND a.date = ?"
        params.append(date)

    query += " ORDER BY a.date DESC, s.name ASC LIMIT 1000;"
    records = conn.execute(query, params).fetchall()
    conn.close()

    return jsonify([dict(r) for r in records])

@app.route('/api/attendance/mark', methods=['POST'])
def mark_attendance():
    if not check_auth(['Faculty', 'Admin']):
        return jsonify({"message": "Unauthorized privileges to mark attendance."}), 403

    data = request.json or {}
    subject_id = data.get('subject_id')
    date = data.get('date')
    records = data.get('records') # Expected format: [{"student_id": 1, "status": "Present"}, ...]

    if not subject_id or not date or not records:
        return jsonify({"success": False, "message": "Subject ID, Date, and student logs are required."}), 400

    conn = get_db_connection()
    cursor = conn.cursor()
    
    try:
        for r in records:
            s_id = r.get('student_id')
            status = r.get('status')
            if s_id and status:
                # Insert or update attendance log
                cursor.execute("""
                    INSERT INTO attendance (student_id, subject_id, date, status)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(student_id, subject_id, date) DO UPDATE SET status=excluded.status;
                """, (s_id, subject_id, date, status))
        
        conn.commit()
        conn.close()
        
        # After marking attendance, trigger the AI model to update risk profiles and trigger alerts
        try:
            update_student_risks_in_db()
        except Exception as ex:
            print(f"AI Risk prediction update failed: {ex}")
            
        return jsonify({"success": True, "message": "Attendance logs saved and AI predictions updated successfully."})
    except Exception as e:
        conn.close()
        return jsonify({"success": False, "message": f"Error saving logs: {str(e)}"}), 500

@app.route('/api/attendance/predict', methods=['POST'])
def trigger_prediction():
    if not check_auth(['Admin', 'Faculty']):
        return jsonify({"message": "Unauthorized"}), 403
    try:
        update_student_risks_in_db()
        return jsonify({"success": True, "message": "AI model ran predictions and updated database risk logs."})
    except Exception as ex:
        return jsonify({"success": False, "message": f"AI model run failed: {str(ex)}"}), 500

@app.route('/api/attendance/student-stats/<int:student_id>', methods=['GET'])
def get_student_stats(student_id):
    if not check_auth(['Admin', 'Faculty', 'Student']):
        return jsonify({"message": "Unauthorized"}), 403

    if session.get('role') == 'Student' and session.get('reference_id') != student_id:
        return jsonify({"message": "Forbidden"}), 403

    conn = get_db_connection()
    
    # Query student info
    student = conn.execute("SELECT * FROM students WHERE id = ?;", (student_id,)).fetchone()
    if not student:
        conn.close()
        return jsonify({"success": False, "message": "Student not found"}), 404

    # Query attendance grouped by subject
    query = """
        SELECT sub.id as subject_id, sub.name as subject_name, sub.code as subject_code,
               SUM(CASE WHEN a.status='Present' THEN 1 ELSE 0 END) as attended,
               COUNT(a.status) as total
        FROM subjects sub
        LEFT JOIN attendance a ON sub.id = a.subject_id AND a.student_id = ?
        GROUP BY sub.id;
    """
    subject_stats = conn.execute(query, (student_id,)).fetchall()
    
    stats_list = []
    total_attended = 0
    total_classes = 0

    for row in subject_stats:
        attended = row['attended'] or 0
        total = row['total'] or 0
        pct = (attended / total * 100) if total > 0 else 100.0 # default to 100% if no classes held

        total_attended += attended
        total_classes += total

        stats_list.append({
            "subject_id": row['subject_id'],
            "subject_name": row['subject_name'],
            "subject_code": row['subject_code'],
            "attended": attended,
            "total": total,
            "percentage": round(pct, 1)
        })

    overall_pct = (total_attended / total_classes * 100) if total_classes > 0 else 100.0

    conn.close()

    return jsonify({
        "student": dict(student),
        "overall_percentage": round(overall_pct, 1),
        "total_attended": total_attended,
        "total_classes": total_classes,
        "subject_breakdown": stats_list
    })


# ----------------- API ALERTS LOGS -----------------

@app.route('/api/alerts', methods=['GET'])
def list_alerts():
    if not check_auth(['Admin', 'Faculty', 'Student']):
        return jsonify({"message": "Unauthorized"}), 403

    conn = get_db_connection()
    
    if session.get('role') == 'Student':
        alerts = conn.execute("""
            SELECT al.*, s.name as student_name, sub.name as subject_name
            FROM alerts al
            JOIN students s ON al.student_id = s.id
            JOIN subjects sub ON al.subject_id = sub.id
            WHERE al.student_id = ?
            ORDER BY al.date_sent DESC;
        """, (session.get('reference_id'),)).fetchall()
    else:
        # Admin or Faculty
        alerts = conn.execute("""
            SELECT al.*, s.name as student_name, s.roll_number, sub.name as subject_name
            FROM alerts al
            JOIN students s ON al.student_id = s.id
            JOIN subjects sub ON al.subject_id = sub.id
            ORDER BY al.date_sent DESC LIMIT 200;
        """).fetchall()
        
    conn.close()
    return jsonify([dict(a) for a in alerts])


# ----------------- EXPORT REPORTS -----------------

@app.route('/api/reports/excel', methods=['GET'])
def export_excel():
    if not check_auth(['Admin', 'Faculty']):
        return redirect(url_for('login_page'))

    conn = get_db_connection()
    
    # Query database to aggregate attendance per student
    students = conn.execute("SELECT id, name, roll_number, risk_level FROM students ORDER BY name ASC;").fetchall()
    subjects = conn.execute("SELECT id, name, code FROM subjects ORDER BY code ASC;").fetchall()

    wb = Workbook()
    ws = wb.active
    ws.title = "Attendance Report"

    # Style definitions
    title_font = Font(name='Arial', size=16, bold=True, color='FFFFFF')
    header_font = Font(name='Arial', size=11, bold=True, color='FFFFFF')
    body_font = Font(name='Arial', size=10)
    bold_body_font = Font(name='Arial', size=10, bold=True)
    
    title_fill = PatternFill(start_color='1F4E79', end_color='1F4E79', fill_type='solid') # Navy blue
    header_fill = PatternFill(start_color='2F5597', end_color='2F5597', fill_type='solid') # Lighter blue
    
    thin_border = Border(
        left=Side(style='thin', color='BFBFBF'),
        right=Side(style='thin', color='BFBFBF'),
        top=Side(style='thin', color='BFBFBF'),
        bottom=Side(style='thin', color='BFBFBF')
    )

    # 1. Main Title
    ws.merge_cells('A1:G1')
    ws['A1'] = "Attendance Shortage Alert System - Master Report"
    ws['A1'].font = title_font
    ws['A1'].fill = title_fill
    ws['A1'].alignment = Alignment(horizontal='center', vertical='center')
    ws.row_dimensions[1].height = 40

    # 2. Table Headers
    headers = ["Roll Number", "Student Name", "Overall Attendance %", "Risk Level"]
    for sub in subjects:
        headers.append(f"{sub['name']} ({sub['code']})")
    
    ws.append([]) # spacer
    ws.append(headers)
    ws.row_dimensions[3].height = 25

    # Style the headers row
    for col_idx in range(1, len(headers) + 1):
        cell = ws.cell(row=3, column=col_idx)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        cell.border = thin_border

    # 3. Add Student Data
    for student in students:
        s_id = student['id']
        row_data = [student['roll_number'], student['name']]
        
        # Calculate overall attendance %
        att = conn.execute("""
            SELECT status, COUNT(*) as count FROM attendance 
            WHERE student_id = ? GROUP BY status;
        """, (s_id,)).fetchall()
        counts = {r['status']: r['count'] for r in att}
        total = sum(counts.values())
        present = counts.get('Present', 0)
        overall_pct = (present / total * 100) if total > 0 else 100.0
        
        row_data.append(round(overall_pct, 1))
        row_data.append(student['risk_level'])

        # Query each subject's attendance pct
        for sub in subjects:
            s_att = conn.execute("""
                SELECT status, COUNT(*) as count FROM attendance 
                WHERE student_id = ? AND subject_id = ? GROUP BY status;
            """, (s_id, sub['id'])).fetchall()
            s_counts = {r['status']: r['count'] for r in s_att}
            s_total = sum(s_counts.values())
            s_present = s_counts.get('Present', 0)
            s_pct = (s_present / s_total * 100) if s_total > 0 else 100.0
            
            row_data.append(f"{s_present}/{s_total} ({round(s_pct, 1)}%)")

        ws.append(row_data)
        curr_row = ws.max_row
        ws.row_dimensions[curr_row].height = 20
        
        # Style student rows
        for col_idx in range(1, len(row_data) + 1):
            cell = ws.cell(row=curr_row, column=col_idx)
            cell.font = body_font
            cell.border = thin_border
            
            # Alignments
            if col_idx == 1 or col_idx >= 3:
                cell.alignment = Alignment(horizontal='center', vertical='center')
            else:
                cell.alignment = Alignment(horizontal='left', vertical='center')
                
            # Highlight Risk levels
            if col_idx == 4: # Risk Column
                val = cell.value
                cell.font = bold_body_font
                if val == "High Risk":
                    cell.fill = PatternFill(start_color='FFD2D2', end_color='FFD2D2', fill_type='solid') # Red
                elif val == "Medium Risk":
                    cell.fill = PatternFill(start_color='FFEAA7', end_color='FFEAA7', fill_type='solid') # Yellow
                else:
                    cell.fill = PatternFill(start_color='D4EDDA', end_color='D4EDDA', fill_type='solid') # Green

    # Adjust Column Widths
    for col in ws.columns:
        max_len = max(len(str(cell.value or '')) for cell in col)
        col_letter = col[0].column_letter
        ws.column_dimensions[col_letter].width = max(max_len + 3, 12)

    conn.close()

    # Save to a memory stream and return
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    filename = f"Attendance_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    return send_file(
        output,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=filename
    )


@app.route('/api/reports/pdf', methods=['GET'])
def export_pdf():
    if not check_auth(['Admin', 'Faculty']):
        return redirect(url_for('login_page'))

    conn = get_db_connection()
    students = conn.execute("SELECT id, name, roll_number, risk_level FROM students ORDER BY name ASC;").fetchall()
    conn.close()

    # Create PDF Doc
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    story = []

    # Styles
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        name='TitleStyle',
        parent=styles['Heading1'],
        fontName='Helvetica-Bold',
        fontSize=18,
        textColor=colors.HexColor('#1F4E79'),
        alignment=1, # Center
        spaceAfter=15
    )
    subtitle_style = ParagraphStyle(
        name='SubTitleStyle',
        parent=styles['Normal'],
        fontName='Helvetica',
        fontSize=10,
        textColor=colors.HexColor('#555555'),
        alignment=1, # Center
        spaceAfter=25
    )
    table_cell_style = ParagraphStyle(
        name='TableCellStyle',
        parent=styles['Normal'],
        fontSize=9,
        leading=11
    )
    table_header_style = ParagraphStyle(
        name='TableHeaderStyle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=9,
        leading=11,
        textColor=colors.white
    )

    story.append(Paragraph("Attendance Shortage Alert System - Risk Master Report", title_style))
    story.append(Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | Target: Under 75% Attendance Warning", subtitle_style))

    # Construct Report Table
    data = [[
        Paragraph("Roll Number", table_header_style), 
        Paragraph("Student Name", table_header_style), 
        Paragraph("Overall Attendance %", table_header_style), 
        Paragraph("AI Risk Assessment", table_header_style)
    ]]

    # Connect to DB to load attendance percentages
    conn = get_db_connection()
    
    for s in students:
        s_id = s['id']
        att = conn.execute("""
            SELECT status, COUNT(*) as count FROM attendance 
            WHERE student_id = ? GROUP BY status;
        """, (s_id,)).fetchall()
        counts = {r['status']: r['count'] for r in att}
        total = sum(counts.values())
        present = counts.get('Present', 0)
        overall_pct = (present / total * 100) if total > 0 else 100.0

        # Style based on Risk
        risk_color = '#D4EDDA' # green
        if s['risk_level'] == "High Risk":
            risk_color = '#FFD2D2' # red
        elif s['risk_level'] == "Medium Risk":
            risk_color = '#FFEAA7' # yellow

        data.append([
            Paragraph(s['roll_number'], table_cell_style),
            Paragraph(s['name'], table_cell_style),
            Paragraph(f"{overall_pct:.1f}%", table_cell_style),
            Paragraph(f"<b><font color='black'>{s['risk_level']}</font></b>", ParagraphStyle('RiskText', parent=table_cell_style, backColor=colors.HexColor(risk_color), borderPadding=4))
        ])

    conn.close()

    # Table layout
    # Widths sum to 550 (letter is 612 wide, minus 60 for margins = 552 printable width)
    col_widths = [100, 200, 120, 130]
    
    report_table = Table(data, colWidths=col_widths)
    report_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#1F4E79')),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOTTOMPADDING', (0,0), (-1,0), 8),
        ('TOPPADDING', (0,0), (-1,0), 8),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#BFBFBF')),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#F9F9F9')]),
        ('TOPPADDING', (0,1), (-1,-1), 6),
        ('BOTTOMPADDING', (0,1), (-1,-1), 6),
    ]))

    story.append(report_table)
    doc.build(story)
    
    buffer.seek(0)
    filename = f"Attendance_Risk_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    
    return send_file(
        buffer,
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename
    )


# ----------------- RUN THE FLASK APP -----------------

if __name__ == '__main__':
    # Auto train model if it doesn't exist
    BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
    MODEL_PATH = os.path.join(BASE_DIR, 'models', 'risk_predictor.pkl')
    
    if not os.path.exists(MODEL_PATH):
        print("Initial ML training required...")
        try:
            from train_model import train_and_save_model
            train_and_save_model()
        except Exception as e:
            print(f"Error training initial model: {e}")
            
    app.run(debug=True, host='0.0.0.0', port=5000)
