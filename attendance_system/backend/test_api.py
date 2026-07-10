import sqlite3
import os
import unittest
import pickle
import pandas as pd
from werkzeug.security import generate_password_hash, check_password_hash

# Define paths
BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
DB_PATH = os.path.join(BASE_DIR, 'database', 'attendance.db')
MODEL_PATH = os.path.join(BASE_DIR, 'models', 'risk_predictor.pkl')

class TestAttendanceSystemBackend(unittest.TestCase):
    
    def setUp(self):
        # We ensure database and model paths exist (using the already initialized DB/model)
        self.db_exists = os.path.exists(DB_PATH)
        self.model_exists = os.path.exists(MODEL_PATH)
        
    def test_database_connection(self):
        """Test if the SQLite database is reachable and has the expected schema."""
        self.assertTrue(self.db_exists, "Database file does not exist. Initialize db first!")
        
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        # Verify table names
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = [row[0] for row in cursor.fetchall()]
        
        expected_tables = ['students', 'faculty', 'subjects', 'attendance', 'alerts', 'users']
        for table in expected_tables:
            self.assertIn(table, tables, f"Expected table '{table}' is missing in the database.")
            
        conn.close()
        
    def test_user_authentication_logic(self):
        """Test hashing and matching password utilities."""
        password = "testpassword123"
        hashed = generate_password_hash(password)
        
        self.assertTrue(check_password_hash(hashed, password))
        self.assertFalse(check_password_hash(hashed, "wrongpassword"))
        
    def test_ml_model_prediction(self):
        """Test loading the ML model and running dummy features prediction."""
        self.assertTrue(self.model_exists, "AI Model file (.pkl) is missing. Run model training first!")
        
        with open(MODEL_PATH, 'rb') as f:
            model = pickle.load(f)
            
        # Mock features: [current_pct, recent_pct, consecutive_absences, week_number]
        # Scenario A: High attendance student
        features_a = pd.DataFrame([{
            'current_pct': 92.5,
            'recent_pct': 100.0,
            'consecutive_absences': 0,
            'week_number': 12
        }])
        
        # Scenario B: Low attendance, missing consecutive classes
        features_b = pd.DataFrame([{
            'current_pct': 60.0,
            'recent_pct': 33.3,
            'consecutive_absences': 3,
            'week_number': 12
        }])
        
        prob_a = model.predict_proba(features_a)[0][1]
        prob_b = model.predict_proba(features_b)[0][1]
        
        print(f"\n[Test ML Model] Low Risk Case Probability: {prob_a:.4f}")
        print(f"[Test ML Model] High Risk Case Probability: {prob_b:.4f}")
        
        # Risk levels check: Low risk should have much lower probability of shortage than high risk
        self.assertGreater(prob_b, prob_a, "Borderline/Low attendance student must be predicted at a higher shortage risk than safe student.")
        
    def test_attendance_records(self):
        """Verify attendance records exist in the database."""
        conn = sqlite3.connect(DB_PATH)
        cursor = conn.cursor()
        
        cursor.execute("SELECT COUNT(*) FROM attendance;")
        count = cursor.fetchone()[0]
        
        print(f"[Test DB Stats] Total attendance logs checked: {count}")
        self.assertGreater(count, 0, "No attendance records found. Database must be seeded.")
        
        conn.close()

if __name__ == '__main__':
    unittest.main()
