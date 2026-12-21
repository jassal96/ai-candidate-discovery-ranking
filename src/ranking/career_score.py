LEVELS = {
    "intern": 0,
    "associate": 1,
    "junior": 2,
    "engineer": 3,
    "senior": 4,
    "lead": 5,
    "staff": 6,
    "principal": 7,
    "manager": 8,
    "director": 9,
}


def calculate_career_score(history):
    """Count upward transitions between known titles, newest records first."""
    levels = []
    for job in reversed(history):
        words = job["title"].casefold().replace("-", " ").split()
        known = [LEVELS[word] for word in words if word in LEVELS]
        if known:
            levels.append(max(known))
    changes = list(zip(levels, levels[1:], strict=False))
    return sum(new > old for old, new in changes) / max(len(changes), 1)
