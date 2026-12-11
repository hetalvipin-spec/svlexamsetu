# svlexamsetu — MySQL-Backed Mock Test & Exam Prep (Android + Desktop Website)

**svlexamsetu** is a responsive multilingual (**English, हिंदी, ગુજરાતી**) Android mobile app and desktop/mobile web PWA backed by **MySQL**, designed for both **Competitive Exams** and **School Exams**.

## Key Features

- **Screen 1 — Login, Mobile OTP Registration & Mobile OTP Password Reset**:
  - Sign in using **User ID or Mobile Number + Password**.
  - **New User Registration via Mobile OTP** (choose preferred medium: English, Hindi, or Gujarati).
  - **Forgot / Change Password via Mobile OTP** on the login screen and inside Account settings.
- **Screen 2 — Competitive Exam & School Exam Mock Test Engine**:
  - **Competitive Exams**: Select Exam (`Bank PRO`, `Bank Clerk`, `Patwari`, `Gramsevak`, `Teacher (TGT)`, `Teacher (PGT)`, `JEE`, `NEET`, `CTET`, `General GK`), State (`Gujarat`, `Rajasthan`, `MP`, `National`), Medium (`English`, `Hindi`, `Gujarati`), Subject, Topic, and desired question count. Scoring: **`+1` for correct, `-1` for incorrect**.
  - **School Exams**: Select Board (`CBSE`, `GBSE`, `RBSE`, `MPBSE`), Class (`Class 5` to `Class 12`), Medium (`English`, `Hindi`, `Gujarati`), **Stream** (`Science`, `Commerce`, `Humanities` for Class 11–12), Subject (tailored by Class & Stream), Topic, and desired question count. Scoring: **`+1` for correct, `0` for incorrect**.
  - **Question Formats**: Objective (**Text & Photo Recognition**), True/False, One Word, Matching, and Fill in the Blank.
  - **Per-Question 1-Minute Timer + Running Exam Timer**: Live 60-second countdown per question (auto-advances when 1 minute expires) alongside running total exam clock.
  - **Scorecard, Review Button & Exam History**: View score, overall percentage across all completed exams, previous exam scores, and click **Review** to inspect all questions, answers, and explanations.
- **Student Question Contribution & Admin Control Panel**:
  - Students can add new questions (including photo recognition uploads) which stay `pending` until verified by Admin.
  - Admins can add, deactivate/activate, modify, or delete users, and add, modify, verify/publish, reject, or delete questions.

## Pre-Seeded Accounts

| Role | User ID | Mobile Number | Password | Medium |
| :--- | :--- | :--- | :--- | :--- |
| **Admin** | `admin` | `9000000001` | `admin123` | English |
| **Student 1** | `student1` | `9000000002` | `student123` | English |
| **Student 2** | `student2` | `9000000003` | `student123` | हिंदी (Hindi) |

## Setup MySQL & Run

1. Initialize and seed MySQL (`127.0.0.1:3306`):
   ```powershell
   cd C:\Users\Admin\.gemini\antigravity\scratch\examsetu
   python setup_mysql.py --write-env
   ```
2. Start server:
   ```powershell
   python server.py --port 8080
   ```
3. Run tests:
   ```powershell
   python -m unittest discover -s tests -v
   ```
