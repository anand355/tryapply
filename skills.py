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