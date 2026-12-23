"""Run: python test_run.py (no API calls)"""

from contextlib import nullcontext
from types import SimpleNamespace as NS
from unittest.mock import MagicMock, patch

import run

assert run.safe_name("../../etc/passwd") == "passwd"
assert run.safe_name("..\\x\\my clip.mp4") == "my_clip.mp4"
assert run.safe_name("..") == "file"


def event(id, type, **fields):
    return NS(id=id, type=type, processed_at="now", **fields)


ask = event("call", "agent.tool_use", name="bash", input={}, evaluated_permission="ask")
denied = event("denied", "agent.tool_use", name="bash", input={}, evaluated_permission="deny")
waiting = event("wait", "session.status_idle", stop_reason=NS(type="requires_action"))
done = event("done", "session.status_idle", stop_reason=NS(type="end_turn"))

# The first stream drops while a call waits; the second replays it in the history.
client = MagicMock()
events = client.beta.sessions.events
events.stream.side_effect = [nullcontext([ask, denied, waiting]), nullcontext([done])]
events.list.side_effect = [[], [ask, denied, waiting]]
with patch("time.sleep"):
    assert run.follow(client, "s", approve=lambda e: False) == "end_turn"
send = client.with_options.return_value.beta.sessions.events.send
send.assert_called_once()  # answered once, not again after the reconnect
assert send.call_args.kwargs["events"][0] == {"type": "user.tool_confirmation", "tool_use_id": "call", "result": "deny"}
print("ok")
