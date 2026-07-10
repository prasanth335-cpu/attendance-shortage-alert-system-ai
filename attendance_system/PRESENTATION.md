# Project Presentation: AttendAI

This document contains a structured presentation slide deck outline for the **Attendance Shortage Alert System Using AI** project. You can copy this structure into PowerPoint, Google Slides, or render it directly as markdown slides.

---

## Slide 1: Title Slide
### ATTENDANCE SHORTAGE ALERT SYSTEM USING AI
*AttendAI - Proactive Predictive Modeling for Student Success*

- **Presented By:** Academic Project Group
- **Domain:** Artificial Intelligence in Education (EdTech)
- **Framework:** Flask, SQLite, Scikit-learn, CSS Glassmorphism

---

## Slide 2: Project Objectives
- **Proactive Early Warning**: Forecast attendance shortages weeks before the end of the term.
- **Automated Interventions**: Generate simulated SMS/Email notifications automatically.
- **Responsive Management Dashboard**: Dual portal access for administrators, faculty, and students.
- **Clean Report Generation**: Single-click export of registers and logs to Excel and PDF formats.

---

## Slide 3: Problem Statement
- **Retrospective Warning**: Standard student systems notify students when they have already breached the 75% threshold, making correction impossible.
- **Trend Neglect**: Basic systems check percentages, ignoring sudden drops in short-term attendance.
- **Administrative Friction**: Faculty spend excessive time manually filtering registers and drafting alerts.

---

## Slide 4: System Architecture
```
                   +-----------------------------+
                   |     HTML/CSS Frontend       |
                   |   (Login, Admin, Faculty,   |
                   |      Student Dashboards)    |
                   +--------------+--------------+
                                  |
                                  | HTTP REST (JSON)
                                  v
                   +--------------+--------------+
                   |        Flask Backend        |
                   |  (REST APIs, Auth Session,  |
                   |     PDF/Excel Compiler)     |
                   +--------------+--------------+
                                  |
                   +--------------+--------------+
                   |      Scikit-learn Engine    |
                   |  (Random Forest Classifier) |
                   +--------------+--------------+
                                  |
                                  v
                   +--------------+--------------+
                   |       SQLite Database       |
                   | (attendance.db, 6 tables)   |
                   +-----------------------------+
```

---

## Slide 5: Key Features
1. **Admin Console**: Full student CRUD directory, manual model trigger, system metrics.
2. **Faculty Desk**: Class selector, date tracker, bulk toggle sheet logs.
3. **Student Portal**: Circular progress checker, subject details, notification history.
4. **AI Engine**: Random Forest predictor of shortage risk, rule-based reasoning explainer.
5. **Exports Module**: Native Excel spreadsheet compiling, PDF report formatting.

---

## Slide 6: Database Schema (SQLite)
The database structure is organized around six clean relational tables:
- **`users`**: Login credentials and role bindings.
- **`students`**: Personal details, current risk levels, and explanations.
- **`faculty`**: Academic department directory.
- **`subjects`**: Course codes mapped to respective instructors.
- **`attendance`**: Class-by-class student presence logs.
- **`alerts`**: Logs of sent SMS and Email warnings.

---

## Slide 7: AI Risk Engine: Feature Engineering
For any student and course subject, the model extracts four variables:
1. **`current_pct`**: Overall attendance rate up to that date.
2. **`recent_pct`**: Attendance rate in the last 6 classes (captures momentum).
3. **`consecutive_absences`**: Consecutive missed classes (captures sudden absences).
4. **`week_number`**: Semester week number (indicates remaining classes).

These inputs are sent to the classifier which predicts the probability of breaching the 75% threshold.

---

## Slide 8: Machine Learning Results
- **Algorithm**: RandomForestClassifier (Scikit-learn)
- **Dataset**: 480 historical feature-samples extracted from synthetic database checkpoints (Weeks 6, 8, 10).
- **Evaluation Performance**:
  - **Accuracy**: 91.0%
  - **Precision**: 93.0% (predicted shortage matches actual)
  - **Recall**: 88.0% (captures actual shortage cases)
- **Classifier Output**: Continual probability maps to:
  - **Low Risk** (<30% probability)
  - **Medium Risk** (30% - 60% probability)
  - **High Risk** (>=60% probability)

---

## Slide 9: Technical Stack
- **Backend Framework**: Python Flask (3.0+)
- **Database Engine**: SQLite3
- **Machine Learning Library**: Scikit-learn (Random Forest)
- **Data Manipulation**: Pandas & Numpy
- **Reporting Engines**: Reportlab (PDF) & Openpyxl (Excel)
- **Frontend Design**: HTML5, Vanilla JS, CSS Glassmorphism variables
- **Charts Engine**: Chart.js

---

## Slide 10: Interface Showcases
- **Unified Login**: Dual authentication toggling.
- **Admin Stats Panel**: Floating counters and risk distribution bar charts.
- **Faculty Class Log**: Slider toggle buttons.
- **Student Board**: Conic gradient circular progress meter, risk banners.

---

## Slide 11: System Workflows
```
  [Faculty Marks Attendance]
             |
             v
  [Database Log Saved]
             |
             v
  [Auto-trigger AI prediction]
             |
             v
  [Calculate Student Features] ----> [Predict Shortage Probability]
                                                  |
                                                  v
  [Create Email/SMS alert log] <---- [Flag Medium or High Risk]
```

---

## Slide 12: Conclusion & Future Scope
### Summary
AttendAI provides a modern, responsive, predictive early warning portal that significantly improves attendance tracking accuracy while saving administrative hours.

### Next Steps
1. Integration with hardware biometric logs (fingerprint, card scanners).
2. Syncing attendance alerts directly with student GPA predictions.
3. Incorporating real email and SMS gateways (Twilio / SendGrid APIs).
