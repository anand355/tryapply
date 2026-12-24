from skills import clean_skills


def test_duplicate_skills():
    result = clean_skills("Python|Python|SQL")
    assert result == {"Python", "SQL"}
def test_skill_normalisation():
    result = clean_skills("p ython|PyThOn|sql|POWER BI")
    assert result == {"Python", "SQL", "Power BI"}
def test_empty_skills():
    assert clean_skills("") == set()


def test_extra_separators():
    assert clean_skills("Python||SQL||") == {"Python", "SQL"}


def test_missing_skills():
    assert clean_skills(None) == set()


def test_whitespace_only():
    assert clean_skills("   |   |   ") == set()


def test_unknown_skills():
    assert clean_skills("UnknownTool|FakeSkill") == {"unknowntool", "fakeskill"}


def test_special_characters():
    assert clean_skills("C|C++|C#") == {"C", "C++", "C#"}