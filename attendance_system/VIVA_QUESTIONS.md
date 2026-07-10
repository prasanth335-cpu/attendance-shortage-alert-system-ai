# Viva Questions & Answers

This study guide lists 20 potential viva/oral examination questions for the **Attendance Shortage Alert System Using AI** project, alongside clear technical answers.

---

### Machine Learning & AI

#### 1. What machine learning model is used in this project, and why?
**Answer:** The project uses a **Random Forest Classifier** from Scikit-learn. Random Forest is an ensemble learning method consisting of multiple decision trees. It is chosen because it handles tabular, mixed-type features (such as percentages and integer counts) very effectively, is robust against overfitting on small datasets, and provides continuous class probability outputs which we map directly to risk scores.

#### 2. What features (inputs) does the model use to predict attendance shortage?
**Answer:** The model relies on four engineered features:
1. `current_pct`: The overall attendance percentage up to the evaluation week.
2. `recent_pct`: The attendance rate in the last 6 classes (identifies short-term slumping).
3. `consecutive_absences`: The count of consecutive classes missed immediately prior.
4. `week_number`: The current week of the semester (captures relative remaining class headroom).

#### 3. What is the target label (output) of your classifier?
**Answer:** The target label is a binary indicator (`1` or `0`). A label of `1` indicates that the student's final attendance in that subject at the end of the term fell below the mandatory 75% threshold, and `0` indicates they met or exceeded 75%.

#### 4. How did you create training data for this model?
**Answer:** Since a real-world term-long dataset wasn't initially available, we wrote a synthetic generation script (`db_init.py`) to create a realistic 12-week database of logs. We then rolled back the logs to Weeks 6, 8, and 10, extracted features at those checkpoints, and mapped them to the student's actual final Week 12 attendance outcomes, yielding 480 training samples.

#### 5. How are "Low Risk", "Medium Risk", and "High Risk" levels defined?
**Answer:** We query the trained model using `predict_proba` which returns the probability $P$ of the student falling below 75% by term-end:
- **Low Risk**: $P < 0.3$ (probability of falling below is low).
- **Medium Risk**: $0.3 \le P < 0.6$ (borderline attendance, slight warning).
- **High Risk**: $P \ge 0.6$ (highly likely to breach the 75% limit soon).

#### 6. How does your system explain "why" a student is at risk?
**Answer:** We use an rule-based post-hoc explainer. If the classifier yields Medium or High Risk, we inspect the input features:
- If `current_pct < 75%`, it notes they have already breached the threshold.
- If `recent_pct < 65%`, it calls out the steep downward trend.
- If `consecutive_absences >= 2`, it highlights consecutive absences.
This maps numeric predictions back to readable text.

#### 7. Why is a classifier used instead of a linear regression model?
**Answer:** While regression could predict the final attendance percentage, our primary goal is categorical risk assessment (breaching vs. not breaching the 75% threshold). A classifier directly models the non-linear boundaries of this decision boundary and naturally handles features like consecutive absences.

---

### Backend & Database

#### 8. What database is used in this project, and how is it structured?
**Answer:** We use **SQLite**, a serverless, self-contained relational database. It is structured into six tables: `users` (auth), `students` (profiles/risks), `faculty` (instructors), `subjects` (course courses), `attendance` (daily logs), and `alerts` (delivery log).

#### 9. How is password security implemented for logins?
**Answer:** Passwords are not saved as plain text. We use Flask's `werkzeug.security` module to generate secure cryptographic hashes using PBKDF2 with a SHA256 salt (`generate_password_hash`). When authenticating, `check_password_hash` compares the verified hash against the password entry.

#### 10. Explain how foreign key constraints are handled in your SQLite database.
**Answer:** By default, SQLite does not enforce foreign keys. In our code, we explicitly run `PRAGMA foreign_keys = ON;` on every database connection. This ensures referential integrity—for example, if a student is deleted, their attendance and alerts records are automatically cleaned up via `ON DELETE CASCADE`.

#### 11. What REST API design principles did you follow?
**Answer:** We designed clean, semantic HTTP endpoints using correct verbs:
- `GET /api/students` to retrieve records.
- `POST /api/students` to create new records.
- `PUT /api/students/<id>` to modify details.
- `DELETE /api/students/<id>` to remove students.
Data exchange is fully formatted in JSON.

#### 12. How does your backend handle session state?
**Answer:** We use Flask's built-in `session` dictionary. It stores the logged-in user's ID, role, and reference ID. Flask signs these session cookies using a cryptographically strong `secret_key` to prevent client-side tampering.

#### 13. How did you implement PDF and Excel exports?
**Answer:**
- **Excel**: We use the `openpyxl` library to write a multi-column workbook dynamically. We apply custom font weights, grid lines, alignment, and fill styles to highlight risk categories.
- **PDF**: We use the `reportlab` library with a `SimpleDocTemplate`. We build a flowable `Table` styled with borders and text cells, sending it back to the client as an inline attachment.

---

### Frontend & UI

#### 14. What design system style did you implement for this project?
**Answer:** We used **glassmorphism** styling. This involves setting semi-transparent card panels with `backdrop-filter: blur(12px)` overlays and subtle white borders on top of dark, vibrant background gradients to create a premium, high-tech interface.

#### 15. How are charts rendered on the dashboards?
**Answer:** We use **Chart.js** loaded via CDN. On load, the admin page calls `/api/dashboard/stats`, reads the JSON payload of risk totals, and binds them to a bar chart element, displaying risk distribution.

#### 16. How is the circular progress bar on the student page constructed?
**Answer:** It is built using a CSS conic gradient:
```css
background: conic-gradient(var(--color) var(--degrees)deg, var(--bg-primary) 0deg);
```
JavaScript calculates the degrees as `(percentage / 100) * 360` and updates the circle element's background property, creating a clean circular progress indicator.

#### 17. How does the faculty mark attendance in bulk?
**Answer:** The portal renders a student table with custom toggles (built using hidden checkboxes styled as sliders). Faculty can toggle states between Present and Absent. When submitted, Javascript loops through the inputs and sends a bulk JSON array of student IDs and statuses to `/api/attendance/mark`.

---

### Project Scope & Architecture

#### 18. What is the alert notification mechanism in the system?
**Answer:** The alert mechanism is simulated. When the database updates or faculty marks attendance, the backend evaluates the student's risk profile. If they fall below 75% or are flagged at risk by the AI, the database writes a log entry in the `alerts` table (randomly selected as SMS or Email) as "Sent", showing mock delivery logs to students.

#### 19. What is the impact of this system in an educational institution?
**Answer:** This system shifts attendance tracking from reactive to proactive. Instead of warning students at the end of the semester when it is too late, the AI model identifies attendance slumps early (e.g., Week 6), giving counselors and instructors time to intervene.

#### 20. How would you scale this project for a university with 10,000+ students?
**Answer:** To scale:
1. Swap SQLite for a production DBMS like PostgreSQL.
2. Introduce a Celery task queue to handle ML model training asynchronously in the background.
3. Integrate real SMS/Email gateways (like Twilio and SendGrid) instead of mockup logs.
4. Add indexation columns to the database on student IDs and dates.
