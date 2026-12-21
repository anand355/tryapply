import csv
table = {}
total_jobs = 0
with open("data/jobs.csv", "r", encoding="utf-8") as file:
    reader = csv.DictReader(file)
    for row in reader:
        skills = row["skills"].split("|")
        for skill in skills:
            if skill not in table:
                table[skill] = 0
            table[skill]+=1
        total_jobs += 1
    result = sorted(table.items(), key=lambda x: x[1], reverse=True)
    for skill, count in result:
        percentage = (count/total_jobs)*100
        print(f"{skill}: {count} ({percentage:.2f}%)")
