import csv
SKILL_NAMES = [
    "Python", "SQL", "Git", "Power BI", "Java",
    "Docker", "PyTorch", "C", "C++", "C#",
    "Linux", "JavaScript", "Machine Learning",
    "Data Science", "PostgreSQL"
]
SKILL_MAP = {}
for name in SKILL_NAMES:
    key = "".join(name.lower().split())
    SKILL_MAP[key] = name
def clean_skills(raw_skills):
    skills = set()

    for skill in (raw_skills or "").split("|"):
        cleaned = " ".join(skill.lower().split())

        if not cleaned:
            continue

        key = cleaned.replace(" ", "")

        skills.add(SKILL_MAP.get(key, cleaned))

    return skills
table = {}
total_jobs = 0
with open("data/jobs.csv", "r", encoding="utf-8") as file:
    reader = csv.DictReader(file)
    for row in reader:
        skills = clean_skills(row["skills"])
        for skill in skills:
            if skill not in table:
                table[skill] = 0
            table[skill]+=1
        total_jobs += 1
    result = sorted(table.items(), key=lambda x: x[1], reverse=True)
    for skill, count in result:
        percentage = (count/total_jobs)*100
        print(f"{skill}: {count} ({percentage:.2f}%)")
