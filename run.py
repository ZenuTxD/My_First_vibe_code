"""Give the video team one job: python run.py "Explain how tides work" [clip.mp4 ...]"""

import json
import re
import sys
import time
from pathlib import Path

import anthropic

ROOT = Path(__file__).parent
BUDGET_CENTS = "1000"  # $10.00 list price for the whole team
MAX_FILE_BYTES = 500_000_000  # Files API limit


def safe_name(name: str) -> str:
    """File names from the sandbox are untrusted: keep only a plain base name."""
    return re.sub(r"[^\w.-]", "_", name.replace("\\", "/").rsplit("/", 1)[-1]).lstrip(".") or "file"


def approve(event) -> bool:
    print(f"\nApproval needed for {event.name}:\n{json.dumps(event.input, indent=2)}")
    try:
        return input("Allow? [y/N] ").strip().lower() == "y"
    except EOFError:  # nobody at the keyboard
        return False


def follow(client, session_id: str, approve=approve) -> str:
    """Print progress and answer approvals until the job stops. Returns why it stopped."""
    seen = set()
    while True:
        try:
            with client.beta.sessions.events.stream(session_id) as stream:
                # A stream has only new events, so catch up from the history first.
                history = [e for e in client.beta.sessions.events.list(session_id) if e.processed_at]
                answered = {e.tool_use_id for e in history if e.type in ("user.tool_confirmation", "agent.tool_result")}
                for events in (history, stream):
                    for event in events:
                        if event.id in seen:
                            continue
                        seen.add(event.id)
                        if event.type == "agent.message":
                            print("\n" + "".join(b.text for b in event.content if b.type == "text"))
                        elif event.type == "agent.tool_use" and event.evaluated_permission == "ask":
                            if event.id not in answered:
                                result = "allow" if approve(event) else "deny"
                                reply = {"type": "user.tool_confirmation", "tool_use_id": event.id, "result": result}
                                # Extra retries: the call waits until it has an answer.
                                client.with_options(max_retries=20).beta.sessions.events.send(session_id, events=[reply])
                        elif event.type == "span.outcome_evaluation_end":
                            print(f"\n[Grader: {event.result}] {event.explanation}")
                        elif event.type == "session.error":
                            print(f"\n[Session error] {event.error.message}")
                        elif event.type == "session.status_terminated":
                            return "terminated"
                        elif event.type == "session.status_idle" and event.stop_reason.type != "requires_action":
                            return event.stop_reason.type
        except anthropic.APIError as error:
            if getattr(error, "status_code", None) in (400, 401, 403, 404):
                raise
        time.sleep(1)  # the stream dropped or ended early: reconnect


def download(client, session_id: str) -> None:
    folder = ROOT / "outputs" / session_id
    for _ in range(5):  # new files take a few seconds to be listed
        time.sleep(2)
        files = [
            f
            for f in client.beta.files.list(scope_id=session_id, betas=["managed-agents-2026-04-01"])
            if f.downloadable  # the list also holds the uploaded clips
        ]
        if files:
            break
    else:
        print("\nNo output files were delivered.")
        return
    folder.mkdir(parents=True, exist_ok=True)
    for f in files:
        path = folder / safe_name(f.filename)
        if path.exists():
            path = folder / f"{f.id}-{path.name}"
        client.files.download(f.id).write_to_file(path)
        print(f"Saved {path}")


def main() -> None:
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    task, clips = sys.argv[1], [Path(p) for p in sys.argv[2:]]
    names = [safe_name(p.name) for p in clips]
    for clip in clips:
        if not clip.is_file():
            sys.exit(f"Not a file: {clip}")
        if clip.stat().st_size > MAX_FILE_BYTES:
            sys.exit(f"Over the 500 MB upload limit: {clip}")
    if len(set(names)) < len(names):
        sys.exit("Two clips have the same name. Rename one.")
    lock = ROOT / "claude-lock.json"
    if not lock.exists():
        sys.exit("The team doesn't exist yet. Follow the setup in README.md.")
    resources = json.loads(lock.read_text())["resources"]

    client = anthropic.Anthropic()
    mounts = []
    for clip, name in zip(clips, names):
        print(f"Uploading {clip}")
        with clip.open("rb") as f:
            mounts.append({"type": "file", "file_id": client.files.upload(file=f).id, "mount_path": f"/{name}"})
    if names:
        task += "\n\nThe user's footage:\n" + "\n".join(f"/mnt/session/uploads/{n}" for n in names)

    session = client.beta.sessions.create(
        agent=resources["./agents/leader.md"]["id"],
        environment_id=resources["./environments/video-team.yaml"]["id"],
        async_tools={"type": "enabled"},
        budget={"type": "limit", "max_list_cost": {"amount": BUDGET_CENTS, "currency": "USD"}},
        resources=mounts,
        initial_events=[
            {
                "type": "user.define_outcome",
                "description": task,
                "rubric": {"type": "text", "content": (ROOT / "rubric.md").read_text()},
                "max_iterations": 3,
            }
        ],
    )
    print(f"Watch:   https://platform.claude.com/workspaces/default/agents/sessions/{session.id}")
    print(f"Message: ant beta:sessions connect {session.id}")

    reason = follow(client, session.id)
    download(client, session.id)
    results = [o.result for o in client.beta.sessions.retrieve(session.id).outcome_evaluations]
    print(f"\nStopped: {reason}. Grader: {results[-1] if results else 'no result'}.")
    if reason == "budget_reached":
        print("The spending cap was reached. Raise the session's budget to continue it.")
    if not results or results[-1] != "satisfied":
        sys.exit("The video did not pass the checklist. Read review.md before you use it.")


if __name__ == "__main__":
    main()
