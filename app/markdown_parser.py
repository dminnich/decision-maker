import re
from dataclasses import dataclass, field


VALID_CLOSES_IN = {
    "1 hour": 3600,
    "1 day": 86400,
    "1 week": 604800,
    "2 weeks": 1209600,
    "3 weeks": 1814400,
}

VALID_RESULTS_DELIVERY = {"email", "git"}
VALID_VOTING_DELIVERY = {"email"}

EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")


@dataclass
class PollData:
    question: str = ""
    participants: list[str] = field(default_factory=list)
    closes_in: str = ""
    closes_in_seconds: int = 0
    results_delivery: str = "email"
    voting_delivery: str = "email"
    options: list[str] = field(default_factory=list)


def parse_poll_markdown(content: str) -> PollData:
    data = PollData()
    lines = content.strip().splitlines()
    current_section = None

    for line in lines:
        stripped = line.strip()

        if stripped.lower().startswith("question:"):
            data.question = stripped[len("question:"):].strip()
            current_section = None
        elif stripped.lower().startswith("closes in:"):
            data.closes_in = stripped[len("closes in:"):].strip()
            current_section = None
        elif stripped.lower().startswith("results delivery:"):
            data.results_delivery = stripped[len("results delivery:"):].strip().lower()
            current_section = None
        elif stripped.lower().startswith("voting delivery:"):
            data.voting_delivery = stripped[len("voting delivery:"):].strip().lower()
            current_section = None
        elif stripped.lower().startswith("participants:"):
            current_section = "participants"
            rest = stripped[len("participants:"):].strip()
            if rest:
                current_section = None
        elif stripped.lower().startswith("options:"):
            current_section = "options"
            rest = stripped[len("options:"):].strip()
            if rest:
                current_section = None
        elif current_section == "participants" and stripped.startswith("- "):
            data.participants.append(stripped[2:].strip().lower())
        elif current_section == "options" and stripped.startswith("- "):
            data.options.append(stripped[2:].strip())

    if data.closes_in in VALID_CLOSES_IN:
        data.closes_in_seconds = VALID_CLOSES_IN[data.closes_in]

    return data


def validate_poll_data(data: PollData) -> list[str]:
    errors = []

    if not data.question:
        errors.append("Question is required")
    elif len(data.question) > 500:
        errors.append("Question must be 500 characters or fewer")
    elif "\n" in data.question or "\r" in data.question:
        errors.append("Question must not contain newline characters")

    if not data.participants:
        errors.append("At least one participant is required")
    elif len(data.participants) > 100:
        errors.append("Maximum 100 participants allowed")

    for email in data.participants:
        if not EMAIL_REGEX.match(email):
            errors.append(f"Invalid email address: {email}")

    if len(data.participants) != len(set(data.participants)):
        errors.append("Duplicate participant email addresses are not allowed")

    if data.closes_in not in VALID_CLOSES_IN:
        errors.append(f"Invalid 'Closes in' value: '{data.closes_in}'. Must be one of: {', '.join(VALID_CLOSES_IN.keys())}")

    if len(data.options) < 2:
        errors.append("At least 2 options are required")
    elif len(data.options) > 10:
        errors.append("Maximum 10 options allowed")

    if data.results_delivery not in VALID_RESULTS_DELIVERY:
        errors.append(f"Invalid results delivery method: '{data.results_delivery}'. Must be one of: {', '.join(VALID_RESULTS_DELIVERY)}")

    if data.voting_delivery not in VALID_VOTING_DELIVERY:
        errors.append(f"Invalid voting delivery method: '{data.voting_delivery}'. Must be one of: {', '.join(VALID_VOTING_DELIVERY)}")

    for opt in data.options:
        if not opt:
            errors.append("Options cannot be empty")
            break
        if len(opt) > 1024:
            errors.append(f"Option too long (max 1024 chars): {opt[:50]}...")
            break

    return errors
