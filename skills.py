import re
SKILL_NAMES = [
    # Programming languages
    "Python", "Java", "JavaScript", "TypeScript",
    "C", "C++", "C#", "Go", "Kotlin", "Swift", "Rust",

    # Databases
    "SQL", "MySQL", "PostgreSQL", "MongoDB", "Redis",

    # Software development
    "Git", "GitHub", "Docker", "Kubernetes",
    "React", "Node.js", "FastAPI", "Django", "Flask",

    # AI and Data
    "Machine Learning", "Deep Learning", "Data Science",
    "PyTorch", "TensorFlow", "Pandas", "NumPy",
    "Power BI", "Tableau",

    # Cloud and operating systems
    "AWS", "Azure", "GCP", "Linux",

    # Embedded systems
    "Arduino", "Verilog", "FPGA", "RTOS",
    "STM32", "Raspberry Pi"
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
def extract_skills(description):
    detected_skills = set()

    for skill in SKILL_NAMES:
        pattern = rf"(?<!\w){re.escape(skill)}(?![\w+#])"

        if re.search(pattern, description, re.IGNORECASE):
            detected_skills.add(skill)

    return detected_skills