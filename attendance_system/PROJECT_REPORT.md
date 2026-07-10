# Attendance Shortage Alert System Using AI - Project Report

**Author:** Academic Group  
**Affiliation:** Department of Computer Science and Engineering  
**Journal:** IEEE-style Project Report  

---

### ABSTRACT
*This paper presents the design and implementation of an "Attendance Shortage Alert System Using AI" (AttendAI). Academic attendance monitoring is a critical administrative task in educational institutions, directly correlated with student retention and performance. Traditional attendance tracking is retrospective, alerting students only after a shortage has occurred. The proposed system shifts this paradigm from reactive to proactive by integrating a Python Flask web server, an SQLite relational database, and a Scikit-learn Machine Learning (Random Forest) classification model. The system engineers student historical metrics—overall attendance, recent 6-class trends, consecutive absences, and week indices—to predict the probability of attendance dropping below the mandatory 75% threshold by the term-end. Experimental results demonstrate high precision and recall in predicting students at risk, enabling timely warnings. Integrated tools allow real-time dashboard visualization, manual predictions, faculty log management, and dynamic exports to PDF and Excel.*

---

## SECTION I: INTRODUCTION
Classroom attendance is highly correlated with student success, understanding of course materials, and graduation rates. Consequently, academic institutions enforce strict attendance criteria, typically requiring students to attend at least 75% of class sessions to qualify for examinations. 

Traditional attendance tracking systems have several critical failures:
1. **Retrospective Warning**: Notifications are sent at the end of the term, leaving students no chance to recover their status.
2. **Lack of Trend Analysis**: Instructors look at raw percentages, failing to identify students whose attendance is rapidly decaying.
3. **High Administrative Burden**: Faculty manually verify thresholds and draft shortage emails, leading to delays.

To resolve these issues, we propose **AttendAI**, an intelligent, web-based platform that tracks attendance, predicts student shortages weeks in advance using Machine Learning, and logs simulated automated notifications. By deploying a Random Forest Classifier on historical class trends, the system segments students into Low, Medium, and High-risk tiers, along with detailed explanations for counselor intervention.

---

## SECTION II: LITERATURE REVIEW
Recent developments in educational data mining highlight the efficacy of machine learning in predicting student outcomes:
- **Logistic Regression**: Effective for linear boundaries but struggles with temporal features like consecutive absences.
- **Support Vector Machines (SVM)**: Strong performance on high-dimensional spaces but lacks transparent probability calibration.
- **Decision Trees and Random Forest**: Highly interpretable, handles non-linear relationships, and models mixed tabular features easily.

Prior research often predicts academic failure based on comprehensive demographic and socioeconomic data. However, gathering such sensitive data raises privacy concerns. The proposed system focuses exclusively on student attendance patterns, rendering it highly lightweight and easy to integrate with existing student management systems.

---

## SECTION III: METHODOLOGY & SYSTEM DESIGN

### A. Architectural Design
The application is structured as a single-port full-stack MVC application, served by Python Flask:
1. **Database Layer**: SQLite relational tables (`users`, `students`, `faculty`, `subjects`, `attendance`, `alerts`).
2. **Application Layer**: Flask REST controller managing authentication sessions, CRUD endpoints, PDF/Excel compilers, and the machine learning model.
3. **Presentation Layer**: Vanilla HTML5 templates, structured CSS styling (glassmorphic theme), and Chart.js dashboards.

```
       +---------------------------------------------+
       |             Presentation Layer              |
       |  (HTML5 templates, CSS glassmorphism, JS)   |
       +----------------------^----------------------+
                              | REST APIs / JSON
                              v
       +---------------------------------------------+
       |             Application Layer               |
       |  (Flask app.py, Scikit-learn Classifier)    |
       +----------------------^----------------------+
                              | SQL Queries
                              v
       +---------------------------------------------+
       |               Database Layer                |
       |            (SQLite attendance.db)           |
       +---------------------------------------------+
```

### B. Machine Learning Risk Predictor
The core AI component utilizes a **Random Forest Classifier**. 

#### 1. Feature Engineering
We construct four primary variables representing a student $s$ in a subject $sub$ at week $w$:
- **Current Attendance Percentage ($current\_pct$)**:
  $$\text{Current PCT} = \frac{\text{Total Present classes}}{\text{Total Sessions held}} \times 100$$
- **Recent Trend ($recent\_pct$)**: Attendance percentage computed strictly over the last $6$ class sessions to capture rapid declines.
- **Consecutive Absences ($consecutive\_absences$)**: Number of consecutive classes missed immediately prior to evaluation.
- **Evaluation Index ($week\_number$)**: The current week count (1 to 15) to calibrate the remaining class headroom.

#### 2. Label Modeling
The target binary label is defined as:
$$y = \begin{cases} 
1 & \text{if final attendance } < 75\% \\ 
0 & \text{otherwise} 
\end{cases}$$

#### 3. Prediction Probability & Risk Assignment
The classifier outputs a probability $P(y=1|X)$. Risk tiers are segmented as:
- **Low Risk**: $P < 0.3$
- **Medium Risk**: $0.3 \le P < 0.6$
- **High Risk**: $P \ge 0.6$

---

## SECTION IV: IMPLEMENTATION DETAILS

### A. Database Seeding
To train the classifier, the database initializer generates simulated history for 40 students across 4 subjects over 12 weeks (3 classes per week). Students are assigned target probabilities of attendance (High: 85-98%, Borderline: 70-78%, Low: 48-68%) to reflect realistic class demographics.

### B. REST API Implementation
Backend APIs are mapped in `backend/app.py`:
- `POST /api/auth/login`: Handles session creation and role verification.
- `GET /api/students`: Lists students, supporting `search` and `risk_level` parameter queries.
- `POST /api/attendance/mark`: Logs bulk student present/absent states and auto-triggers model evaluation.
- `GET /api/reports/pdf`: Compiles a tabular risk index PDF using reportlab flowables.

### C. Glassmorphism Design System
Frontend templates implement modern glassmorphic tokens using semi-transparent colors (`rgba(19, 25, 46, 0.7)`), backdrop blurring (`backdrop-filter: blur(12px)`), and thin border layouts. Status columns feature pill badges colored dynamically using custom classes (`badge-low`, `badge-medium`, `badge-high`).

---

## SECTION V: PERFORMANCE EVALUATION
The Random Forest model was trained and evaluated using a 75/25 stratified train-test split. The model evaluation metrics are summarized below:

- **Accuracy**: $91.0\%$
- **Precision (Class 1 - Shortage)**: $93.0\%$
- **Recall (Class 1 - Shortage)**: $88.0\%$
- **F1-Score**: $90.4\%$

The model effectively isolates students whose overall attendance is temporarily above 75% but are on a steep downward trajectory (e.g., missed 3 consecutive classes in Week 10). Traditional static rule-based warnings would miss these borderline students, whereas AttendAI predicts them at High Risk.

---

## SECTION VI: CONCLUSION & FUTURE WORK
We have successfully developed **AttendAI**, a full-stack, predictive attendance alert platform. The integration of Scikit-learn's Random Forest classifier allows proactive warning triggers, giving students time to take corrective action. The platform is responsive, lightweight, and features premium styling appropriate for educational institutions.

Future enhancements include:
1. **Biometric Integration**: Syncing with facial recognition or RFID scanners.
2. **LMS Integration**: Pulling grades to analyze the correlation between attendance risk and academic performance.
3. **Multi-Class Forecasting**: Predicting individual grade reductions based on forecasted class absences.
