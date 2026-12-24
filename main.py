import csv
from analytics import analyse_jobs

with open("data/jobs.csv", "r", encoding="utf-8") as file:
    reader = csv.DictReader(file)
    table, total_jobs, valid_jobs = analyse_jobs(reader)

print(f"Total jobs: {total_jobs}")
print(f"Jobs with skills: {valid_jobs}")
print(f"Jobs without skills: {total_jobs - valid_jobs}")

result = sorted(table.items(), key=lambda x: x[1], reverse=True)

for skill, count in result:
    percentage = (count / valid_jobs) * 100
    print(f"{skill}: {count} ({percentage:.2f}%)")