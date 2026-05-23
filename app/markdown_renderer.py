import re
from collections import Counter
from datetime import datetime, timezone


def render_results(poll, participants) -> str:
    lines = []
    lines.append(f"# Decision Results: {poll.question}")
    lines.append("")

    pollster_email = poll.user.email if poll.user else "Unknown (account deleted)"
    lines.append(f"**Pollster:** {pollster_email}  ")
    lines.append(f"**Opened at:** {_fmt_dt(poll.opened_at)}  ")
    lines.append(f"**Approved at:** {_fmt_dt(poll.approved_at)}  ")
    lines.append(f"**Closed at:** {_fmt_dt(poll.closed_at)}  ")
    lines.append(f"**Results delivery:** {poll.results_delivery}  ")
    lines.append(f"**Voting delivery:** {poll.voting_delivery}")
    lines.append("")

    if poll.force_close_comment:
        lines.append("> **Notice:** This poll was closed by the pollster before its scheduled end date and before full participation.  ")
        lines.append(f"> **Reason:** {poll.force_close_comment}")
        lines.append("")

    vote_counts = Counter()
    for p in participants:
        if p.voted_option:
            vote_counts[p.voted_option] += 1

    if vote_counts:
        max_votes = max(vote_counts.values())
        winners = [opt for opt, count in vote_counts.items() if count == max_votes]

        if len(winners) == 1:
            lines.append(f"## Winner: {winners[0]}")
        else:
            lines.append(f"## Result: Tie between {', '.join(winners)}")
            lines.append("")
            lines.append("The pollster will start outside discussions to determine the next steps.")
    else:
        lines.append("## Result: No votes were cast")

    lines.append("")
    lines.append("## Vote Tally")
    lines.append("")
    lines.append("| Option | Votes |")
    lines.append("|--------|-------|")

    all_options = poll.options if isinstance(poll.options, list) else []
    option_counts = {opt: vote_counts.get(opt, 0) for opt in all_options}
    for opt, count in sorted(option_counts.items(), key=lambda x: x[1], reverse=True):
        lines.append(f"| {opt} | {count} |")

    lines.append("")
    lines.append("## Participant Details")
    lines.append("")
    lines.append("| Participant | Voted | Choice | Comment |")
    lines.append("|-------------|-------|--------|---------|")

    for p in sorted(participants, key=lambda x: x.email):
        voted = "Yes" if p.voted_at else "No"
        choice = p.voted_option or "-"
        comment = p.comment.replace("\r\n", "\n").replace("\r", "\n").replace("|", "\\|").replace("\n", " <br> ") if p.comment else "-"
        lines.append(f"| {p.email} | {voted} | {choice} | {comment} |")

    lines.append("")
    return "\n".join(lines)


def sanitize_filename(question: str, pollster_email: str) -> str:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    q = re.sub(r"[^\w\s-]", "", question)[:50].strip()
    q = re.sub(r"\s+", "_", q)
    p = pollster_email.replace("@", "_at_")
    p = re.sub(r"[^\w.-]", "", p)
    return f"{now}_{p}--{q}.md"


def _fmt_dt(dt: datetime | None) -> str:
    if dt is None:
        return "N/A"
    return dt.strftime("%Y-%m-%d %H:%M:%S UTC")
