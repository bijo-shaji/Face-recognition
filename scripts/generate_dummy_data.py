import pandas as pd
import random
from datetime import datetime, timedelta
import os

# Configuration
OUTPUT_FILE = "attendance_jan_2026_fixed.csv"
STUDENTS_FILE = "student_credentials.csv"

# Baseline students
demo_students = [
    "Aarav Sharma", "Diya Patel", "Arjun Singh", "Ananya Iyer", "Vivaan Gupta",
    "Saisha Reddy", "Aditya Verma", "Kavya Nair", "Ishan Malhotra", "Meenu Joshi",
    "Krishna Das", "Anvi Kulkarni", "Sai Teja", "Zara Khan", "Advait Rao",
    "Kyra Kapoor", "Aryan Bhat", "Riya Sen", "Vihaan Mishra", "Shanaya Bose"
]

# Load registered students if available
if os.path.exists(STUDENTS_FILE):
    students_df = pd.read_csv(STUDENTS_FILE)
    student_list = list(set(students_df['Name'].tolist() + demo_students))
else:
    student_list = demo_students

# Subjects from the app
subjects = [
    "Data Structures", "Operating Systems", "Computer Organization", "Mathematical Foundations",
    "Organizational Behavior", "Financial Management", "Marketing Research", "Business Analytics"
]

# Date range: January 2026
start_date = datetime(2026, 1, 1)
end_date = datetime(2026, 1, 31)

dates = []
current_date = start_date
while current_date <= end_date:
    if current_date.weekday() != 6: # Skip Sundays
        dates.append(current_date.strftime("%Y-%m-%d"))
    current_date += timedelta(days=1)

# Exact Splits (as requested):
# 6 Students -> Low (< 75% for the app's 'Status' logic)
# 12 Students -> Medium
# Rest -> High

random.shuffle(student_list)
low_students = student_list[:6]
med_students = student_list[6:18]
high_students = student_list[18:]

data = []

for student in student_list:
    # Set Day-level attendance probability
    if student in low_students:
        # To get < 75% overall status, they must miss many DAYS.
        day_prob = random.uniform(0.40, 0.60) # Only present on 40-60% of days
    elif student in med_students:
        day_prob = random.uniform(0.78, 0.85) # Medium (78-85%)
    else:
        day_prob = random.uniform(0.95, 1.0) # High (95-100%)
    
    for date in dates:
        # Determine if student is on campus this date
        if random.random() < day_prob:
            # If on campus, they attend most but maybe not all subjects
            for subj in subjects:
                # 90% chance to attend a specific subject if they are on campus that day
                if random.random() < 0.90:
                    time = f"{random.randint(9, 16):02}:{random.randint(0, 59):02}:{random.randint(0, 59):02}"
                    data.append([student, subj, date, time])

# Save to CSV
df = pd.DataFrame(data, columns=["Name", "Subject", "Date", "Time"])
df.to_csv(OUTPUT_FILE, index=False)

print(f"✅ Created '{OUTPUT_FILE}' with fixed probability logic.")
print(f"📉 Low (status < 75%): 6 students")
print(f"📈 Medium (status > 75%): 12 students")
print(f"🏆 High: {len(high_students)} students")
print(f"📊 Total Records: {len(data)}")
