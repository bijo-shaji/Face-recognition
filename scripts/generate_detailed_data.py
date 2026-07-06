import pandas as pd
import random
from datetime import datetime, timedelta

# 20 Unique Random Names
students = [
    "Aarav Sharma", "Diya Patel", "Arjun Singh", "Ananya Iyer", "Vivaan Gupta",
    "Saisha Reddy", "Aditya Verma", "Kavya Nair", "Ishan Malhotra", "Myra Joshi",
    "Krishna Das", "Anvi Kulkarni", "Sai Teja", "Zara Khan", "Advait Rao",
    "Kyra Kapoor", "Aryan Bhat", "Riya Sen", "Vihaan Mishra", "Shanaya Bose"
]

# Date range: February 2025 (28 days)
start_date = datetime(2025, 2, 1)
end_date = datetime(2025, 2, 28)

dates = []
current_date = start_date
while current_date <= end_date:
    if current_date.weekday() != 6: # Excluding Sundays
        dates.append(current_date.strftime("%Y-%m-%d"))
    current_date += timedelta(days=1)

# Grouping Logic
# 20% High (4 students: 0-3)
# 60% Average (12 students: 4-15)
# 20% Low (4 students: 16-19)

data = []

for i, student in enumerate(students):
    if i < 4:
        # High Attendance (90% - 100%)
        prob = random.uniform(0.90, 1.0)
    elif i < 16:
        # Average Attendance (70% - 85%)
        prob = random.uniform(0.70, 0.85)
    else:
        # Very Low Attendance (20% - 45%)
        prob = random.uniform(0.20, 0.45)
    
    for date in dates:
        if random.random() < prob:
            time = f"{random.randint(8, 9):02}:{random.randint(0, 59):02}:{random.randint(0, 59):02}"
            data.append([student, date, time])

# Save to CSV
df = pd.DataFrame(data, columns=["Name", "Date", "Time"])
df.to_csv("detailed_monthly_report.csv", index=False)
print(f"✅ Created 'detailed_monthly_report.csv' with {len(data)} entries.")
print(f"📊 Stats: 20 students, {len(dates)} working days.")
