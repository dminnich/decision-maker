from app.markdown_parser import parse_poll_markdown, validate_poll_data


VALID_TEMPLATE = """Question: What programming language should we use?
Participants:
- alice@example.com
- bob@example.com
Closes in: 1 day
Results delivery: email
Voting delivery: email
Options:
- Python
- Go
- Rust
"""


def test_parse_valid_template():
    data = parse_poll_markdown(VALID_TEMPLATE)
    assert data.question == "What programming language should we use?"
    assert data.participants == ["alice@example.com", "bob@example.com"]
    assert data.closes_in == "1 day"
    assert data.closes_in_seconds == 86400
    assert data.options == ["Python", "Go", "Rust"]
    assert data.results_delivery == "email"
    assert data.voting_delivery == "email"


def test_validate_valid_data():
    data = parse_poll_markdown(VALID_TEMPLATE)
    errors = validate_poll_data(data)
    assert errors == []


def test_validate_missing_question():
    md = """Participants:
- a@example.com
Closes in: 1 hour
Options:
- A
- B
"""
    errors = validate_poll_data(parse_poll_markdown(md))
    assert any("Question" in e for e in errors)


def test_validate_no_participants():
    md = """Question: Test?
Closes in: 1 hour
Options:
- A
- B
"""
    errors = validate_poll_data(parse_poll_markdown(md))
    assert any("participant" in e.lower() for e in errors)


def test_validate_invalid_email():
    md = """Question: Test?
Participants:
- notanemail
Closes in: 1 hour
Options:
- A
- B
"""
    errors = validate_poll_data(parse_poll_markdown(md))
    assert any("Invalid email" in e for e in errors)


def test_validate_duplicate_emails():
    md = """Question: Test?
Participants:
- a@example.com
- a@example.com
Closes in: 1 hour
Options:
- A
- B
"""
    errors = validate_poll_data(parse_poll_markdown(md))
    assert any("Duplicate" in e for e in errors)


def test_validate_invalid_closes_in():
    md = """Question: Test?
Participants:
- a@example.com
Closes in: 5 minutes
Options:
- A
- B
"""
    errors = validate_poll_data(parse_poll_markdown(md))
    assert any("Closes in" in e for e in errors)


def test_validate_too_few_options():
    md = """Question: Test?
Participants:
- a@example.com
Closes in: 1 hour
Options:
- A
"""
    errors = validate_poll_data(parse_poll_markdown(md))
    assert any("2 options" in e for e in errors)


def test_validate_too_many_options():
    options = "\n".join(f"- Option {i}" for i in range(11))
    md = f"""Question: Test?
Participants:
- a@example.com
Closes in: 1 hour
Options:
{options}
"""
    errors = validate_poll_data(parse_poll_markdown(md))
    assert any("10 options" in e for e in errors)


def test_validate_invalid_results_delivery():
    md = """Question: Test?
Participants:
- a@example.com
Closes in: 1 hour
Results delivery: slack
Options:
- A
- B
"""
    errors = validate_poll_data(parse_poll_markdown(md))
    assert any("results delivery" in e.lower() for e in errors)


def test_validate_invalid_voting_delivery():
    md = """Question: Test?
Participants:
- a@example.com
Closes in: 1 hour
Voting delivery: slack
Options:
- A
- B
"""
    errors = validate_poll_data(parse_poll_markdown(md))
    assert any("voting delivery" in e.lower() for e in errors)


def test_all_closes_in_values():
    for val in ["1 hour", "1 day", "1 week", "2 weeks", "3 weeks"]:
        md = f"""Question: Test?
Participants:
- a@example.com
Closes in: {val}
Options:
- A
- B
"""
        data = parse_poll_markdown(md)
        assert data.closes_in_seconds > 0


def test_parse_extra_whitespace():
    md = """  Question:   Spaces everywhere?
Participants:
  - a@example.com
Closes in:   1 hour
Options:
  - Option A
  - Option B
"""
    data = parse_poll_markdown(md)
    assert data.question == "Spaces everywhere?"
    assert data.participants == ["a@example.com"]
    assert data.options == ["Option A", "Option B"]
