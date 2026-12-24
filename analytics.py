from skills import clean_skills


def analyse_jobs(rows):
    table = {}
    total_jobs = 0
    valid_jobs = 0
    for row in rows:
        total_jobs+=1
        skills = clean_skills(row["skills"])
        if not skills:
            continue
        for skill in skills:
            if skill not in table:
                table[skill] = 0
            table[skill]+=1
        valid_jobs += 1
    return table, total_jobs, valid_jobs