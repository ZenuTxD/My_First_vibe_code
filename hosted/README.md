# Video team

This folder is the hosted version. Run every command here from inside `hosted/`.

Four Claude Managed Agents that research, make and edit videos. You talk to the leader; it runs the others.

| File | What it is |
|---|---|
| `agents/leader.md` | Plans, delegates and checks |
| `agents/deep-researcher.md` | Web research with sources |
| `agents/video-maker.md` | Animated scenes, captions and music, made with code |
| `agents/video-editor.md` | Cuts, joins, captions, sound and export |
| `environments/video-team.yaml` | The sandbox they share |
| `rubric.md` | The checklist the final video is graded on. Edit it to your taste |
| `run.py` | Starts one job |

## Setup (once)

```bash
pip install -r requirements.txt
ant auth login   # or set ANTHROPIC_API_KEY, ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
ant apply --dry-run -v agents/leader.md environments/video-team.yaml   # shows the plan, changes nothing
ant apply agents/leader.md environments/video-team.yaml                # creates the team
```

Needs `ant` 2.18.0 or later. Commit the `claude-lock.json` it writes: without it, the next `ant apply` creates a second team. After you edit an agent file, run the last command again.

## Use

```bash
python run.py "Explain how tides work in 45 seconds"
python run.py "Cut this to a 30-second highlight with captions" holiday.mp4
```

Results land in `outputs/<session id>/`. Each clip can be up to 500 MB.

## Cost and privacy

- Each job is capped at $10 (`BUDGET_CENTS` in `run.py`). It can go slightly over.
- Clips are uploaded to your Anthropic account and stay there, with the session history, until you delete them.
