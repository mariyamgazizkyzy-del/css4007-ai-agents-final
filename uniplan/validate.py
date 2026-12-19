MAX_GOAL_LEN = 500


def validate_goal(text):
    if not isinstance(text, str):
        raise ValueError("Input must be a string")
    text = text.strip()
    if not text:
        raise ValueError("Input is empty")
    if len(text) > MAX_GOAL_LEN:
        raise ValueError(f"Input is too long (max {MAX_GOAL_LEN} characters)")
    return text
