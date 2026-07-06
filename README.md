# 🛡️ Smart College Attendance Management System

This is a state-of-the-art attendance management platform leveraging **Face Recognition AI** to provide a secure, touchless, and efficient way to track academic participation.

---

## 🚀 Key Features

### 👨‍🎓 Student Portal
- **Biometric Registration**: Securely enroll using high-precision face encoding.
- **Smart Attendance**: One-click facial scan to mark attendance for specific subjects.
- **Personal Dashboard**: Track your own attendance progress across all subjects with visual progress bars.

### 👩‍🏫 Teacher Portal
- **Subject-Specific Access**: Secure login to manage only your assigned subjects.
- **Detailed Logs**: View real-time attendance records for your classes.
- **Performance Analytics**: Generate monthly summaries and identify students with low attendance.

### 🛡️ Admin Command Center
- **Institutional Management**: Full control to add or remove students and teachers.
- **System-Wide Analytics**: Consolidate logs from all courses and subjects.
- **Biometric Security**: Manage the facial database and system credentials.

---

## 🛠️ Technical Stack
- **Core**: Python 3.12+
- **Frontend**: Streamlit (Modern UI with Custom CSS)
- **AI/CV**: 
  - `face_recognition` (Dlib-based facial landmarks)
  - `OpenCV` (Real-time video processing)
- **Data**: `Pandas` (CSV-based secure local database)

---

## 📂 Project Structure
- `app.py`: Main application engine.
- `requirements.txt`: Python dependencies.
- `registered_faces/`: Encrypted biometric storage.
- `attendance_log.csv`: Centralized immutable attendance ledger.
- `teacher_credentials.csv`: Staff database.
- `student_credentials.csv`: Student identity records.

---

## 🏃‍♂️ How to Run

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Launch Application**:
   ```bash
   streamlit run app.py
   ```

3. **Login Information**:
   - **Admin**: User: `admin` | Pass: `admin123`
   - **Teacher**: Requires registration via Admin Portal.
   - **Student**: Requires registration via Student Portal.

---

## 🛡️ Developed as a Student Project
*Optimized for performance, security, and ease of use.*
