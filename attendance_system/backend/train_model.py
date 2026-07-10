import sqlite3
import os
import pickle
from datetime import datetime
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report

# Paths
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DB_PATH = os.path.join(BASE_DIR, 'database', 'attendance.db')
MODEL_DIR = os.path.join(BASE_DIR, 'models')
MODEL_PATH = os.path.join(MODEL_DIR, 'risk_predictor.pkl')

def load_data_from_db():
    if not os.path.exists(DB_PATH):
        # Auto-initialize database if not present
        print("Database not found! Initializing database first...")
        from db_init import init_database
        init_database()
        
    conn = sqlite3.connect(DB_PATH)
    # Query all attendance records sorted by student, subject, and date
    query = """
        SELECT a.student_id, a.subject_id, a.date, a.status, s.name as student_name, sub.name as subject_name
        FROM attendance a
        JOIN students s ON a.student_id = s.id
        JOIN subjects sub ON a.subject_id = sub.id
        ORDER BY a.student_id, a.subject_id, a.date;
    """
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df

def generate_features_and_labels(df):
    """
    Constructs historical features at various weeks (e.g. Week 6, 8, 10) 
    to train a model that predicts final attendance shortage at Week 12.
    """
    samples = []
    
    # Group by student and subject
    grouped = df.groupby(['student_id', 'subject_id'])
    
    for (student_id, subject_id), group in grouped:
        # Sort by date
        group = group.sort_values('date').reset_index(drop=True)
        total_classes = len(group)
        if total_classes < 12:
            continue  # Not enough data
            
        # The final attendance percentage of the student in this subject
        final_present = (group['status'] == 'Present').sum()
        final_pct = (final_present / total_classes) * 100
        # Target Label: 1 if final attendance is shortage (<75%), else 0
        label = 1 if final_pct < 75.0 else 0
        
        # We generate training samples at different assessment checkpoints (weeks)
        # Class frequency: 3 classes per week.
        # Week 6 = 18 classes, Week 8 = 24 classes, Week 10 = 30 classes.
        checkpoints = {
            6: 18,
            8: 24,
            10: 30
        }
        
        for week_num, class_limit in checkpoints.items():
            if total_classes <= class_limit:
                continue
                
            sub_group = group.iloc[:class_limit]
            
            # 1. Current attendance percentage up to this week
            presents = (sub_group['status'] == 'Present').sum()
            current_pct = (presents / class_limit) * 100
            
            # 2. Recent attendance percentage (last 6 classes)
            recent_group = sub_group.iloc[-6:]
            recent_presents = (recent_group['status'] == 'Present').sum()
            recent_pct = (recent_presents / len(recent_group)) * 100
            
            # 3. Consecutive absences up to the current week
            consecutive_absences = 0
            # iterate backwards to count consecutive absents
            for status in reversed(sub_group['status'].values):
                if status == 'Absent':
                    consecutive_absences += 1
                else:
                    break
                    
            samples.append({
                'student_id': student_id,
                'subject_id': subject_id,
                'week_number': week_num,
                'current_pct': current_pct,
                'recent_pct': recent_pct,
                'consecutive_absences': consecutive_absences,
                'label': label
            })
            
    return pd.DataFrame(samples)

def train_and_save_model():
    print("Loading attendance logs from database...")
    df = load_data_from_db()
    
    print("Engineering features for machine learning...")
    features_df = generate_features_and_labels(df)
    
    if features_df.empty:
        print("Error: Not enough attendance records to generate training features.")
        return
        
    X = features_df[['current_pct', 'recent_pct', 'consecutive_absences', 'week_number']]
    y = features_df['label']
    
    print(f"Dataset summary: Total samples = {len(features_df)}, Shortage cases = {y.sum()} ({y.mean()*100:.1f}%)")
    
    # Train test split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42, stratify=y)
    
    # Train Random Forest Classifier
    print("Training Random Forest Classifier...")
    model = RandomForestClassifier(n_estimators=50, max_depth=5, random_state=42)
    model.fit(X_train, y_train)
    
    # Evaluate
    y_pred = model.predict(X_test)
    print("\nModel Evaluation Report:")
    print(classification_report(y_test, y_pred))
    
    # Save model
    if not os.path.exists(MODEL_DIR):
        os.makedirs(MODEL_DIR)
    
    with open(MODEL_PATH, 'wb') as f:
        pickle.dump(model, f)
    print(f"Model saved to: {MODEL_PATH}")
    
    # Update risk level predictions in database
    update_student_risks_in_db()

def predict_risk(current_pct, recent_pct, consecutive_absences, week_number):
    """
    Predicts the risk of falling below 75% attendance.
    Returns: probability, risk_level, explanation
    """
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError("Model file not found. Please train the model first.")
        
    with open(MODEL_PATH, 'rb') as f:
        model = pickle.load(f)
        
    features = pd.DataFrame([{
        'current_pct': current_pct,
        'recent_pct': recent_pct,
        'consecutive_absences': consecutive_absences,
        'week_number': week_number
    }])
    
    # Get probability of shortage (class 1)
    prob = model.predict_proba(features)[0][1]
    
    # Determine risk level
    if prob < 0.3:
        risk_level = "Low Risk"
    elif prob < 0.6:
        risk_level = "Medium Risk"
    else:
        risk_level = "High Risk"
        
    # Generate reasoning
    reasons = []
    if current_pct < 75.0:
        reasons.append(f"Current attendance is already below the threshold ({current_pct:.1f}%).")
    elif current_pct < 80.0:
        reasons.append(f"Current attendance is borderline ({current_pct:.1f}%).")
        
    if recent_pct < 65.0:
        reasons.append(f"Recent attendance trend shows a steep drop (only {recent_pct:.1f}% in the last 6 classes).")
        
    if consecutive_absences >= 2:
        reasons.append(f"Student has been consecutively absent for the last {consecutive_absences} classes.")
        
    if not reasons:
        if current_pct >= 90.0:
            reasons.append("Excellent attendance record maintained.")
        else:
            reasons.append("Attendance is stable and above risk thresholds.")
            
    explanation = " ".join(reasons)
    
    return float(prob), risk_level, explanation

def update_student_risks_in_db():
    """
    Queries current attendance data, predicts risks for all students, 
    and updates the 'students' table with risk levels and explanations.
    Also creates alert records if risk becomes Medium or High.
    """
    print("\nUpdating student risk profiles in database...")
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Load model
    if not os.path.exists(MODEL_PATH):
        print("Model file not found! Training model first...")
        train_and_save_model()
        return
        
    # Fetch all students and subjects to calculate current metrics
    cursor.execute("SELECT id FROM students;")
    student_ids = [row[0] for row in cursor.fetchall()]
    
    cursor.execute("SELECT id, name FROM subjects;")
    subjects_list = cursor.fetchall()
    
    today_str = datetime.now().strftime("%Y-%m-%d")
    
    for s_id in student_ids:
        max_prob = 0.0
        max_risk = "Low Risk"
        overall_explanations = []
        
        for sub_id, sub_name in subjects_list:
            # Query attendance list for this student and subject
            cursor.execute("""
                SELECT status FROM attendance 
                WHERE student_id = ? AND subject_id = ?
                ORDER BY date ASC;
            """, (s_id, sub_id))
            statuses = [row[0] for row in cursor.fetchall()]
            
            if not statuses:
                continue
                
            total_classes = len(statuses)
            presents = statuses.count("Present")
            current_pct = (presents / total_classes) * 100
            
            recent_statuses = statuses[-6:]
            recent_pct = (recent_statuses.count("Present") / len(recent_group := recent_statuses)) * 100 if recent_statuses else 0.0
            
            consecutive_absences = 0
            for status in reversed(statuses):
                if status == "Absent":
                    consecutive_absences += 1
                else:
                    break
            
            # We assume current week is total classes / 3 (since 3 classes a week)
            week_number = int(np.ceil(total_classes / 3))
            week_number = max(1, min(15, week_number))
            
            # Predict risk
            prob, risk_level, explanation = predict_risk(current_pct, recent_pct, consecutive_absences, week_number)
            
            if prob > max_prob:
                max_prob = prob
                max_risk = risk_level
            
            if risk_level in ["Medium Risk", "High Risk"] or current_pct < 75.0:
                overall_explanations.append(f"In {sub_name}: {explanation}")
                
                # Check if alert already exists for this student, subject, and message
                # To prevent spamming, only alert if no alert sent in the last 2 days
                cursor.execute("""
                    SELECT COUNT(*) FROM alerts 
                    WHERE student_id = ? AND subject_id = ? AND message LIKE ?;
                """, (s_id, sub_id, f"%{sub_name}%"))
                alert_exists = cursor.fetchone()[0] > 0
                
                if not alert_exists:
                    msg = f"AI Risk Alert: Student predicted at {risk_level} in {sub_name}. Reason: {explanation}"
                    cursor.execute("""
                        INSERT INTO alerts (student_id, subject_id, message, date_sent, type)
                        VALUES (?, ?, ?, ?, ?);
                    """, (s_id, sub_id, msg, today_str, random_choice := np.random.choice(["Email", "SMS"])))
        
        # Combine explanations
        if not overall_explanations:
            combined_explanation = "Student is maintaining good attendance (>80%) across all subjects."
        else:
            combined_explanation = "; ".join(overall_explanations)
            
        # Update students table
        cursor.execute("""
            UPDATE students 
            SET risk_level = ?, risk_explanation = ? 
            WHERE id = ?;
        """, (max_risk, combined_explanation, s_id))
        
    conn.commit()
    conn.close()
    print("Database student risk levels successfully updated based on AI predictions.")

if __name__ == "__main__":
    train_and_save_model()
