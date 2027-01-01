import re

ROLES = re.compile(
    r"\b(?:"
    r"(?:ai|ml) (?:research(?:er)?|engineer(?:ing)?|systems?|intern(?:ship)?)"
    r"|(?:it|information technology) (?:support|operations|intern(?:ship)?)"
    r"|(?:qa|quality assurance) (?:engineer(?:ing)?|automation|intern(?:ship)?)"
    r"|quant(?:itative)? (?:research(?:er)?|engineer(?:ing)?|development)"
    r"|data (?:scientist|analysis|analytics|research|engineer|and automation)"
    r"|(?:infrastructure|systems?|network|security|platform|site reliability) engineer(?:ing)?"
    r"|systems? analyst|(?:back|front) end|cyber security)\b"
)


def is_tech_title(title, keywords):

    lower = title.casefold()

    normal = re.sub(r"[\W_]+", " ", lower).strip()

    return bool(ROLES.search(normal)) or any(
        word.casefold() in lower or word.casefold() in normal
        for word in keywords if word
    )
