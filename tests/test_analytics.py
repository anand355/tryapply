from analytics import analyse_jobs


def test_skill_count():
    rows = [
        {"skills": "Python|SQL"},
        {"skills": "Python|Git"},
        {"skills": "SQL"}
    ]

    table, total_jobs, valid_jobs = analyse_jobs(rows)

    assert table == {"Python": 2, "SQL": 2, "Git": 1}
    assert total_jobs == 3
    assert valid_jobs == 3


def test_missing_skills():
    rows = [
        {"skills": "Python"},
        {"skills": ""},
        {"skills": None}
    ]

    table, total_jobs, valid_jobs = analyse_jobs(rows)

    assert table == {"Python": 1}
    assert total_jobs == 3
    assert valid_jobs == 1


def test_duplicate_skills():
    rows = [
        {"skills": "Python|Python|PYTHON"}
    ]

    table, total_jobs, valid_jobs = analyse_jobs(rows)

    assert table == {"Python": 1}
    assert total_jobs == 1
    assert valid_jobs == 1


def test_empty_dataset():
    rows = []

    table, total_jobs, valid_jobs = analyse_jobs(rows)

    assert table == {}
    assert total_jobs == 0
    assert valid_jobs == 0