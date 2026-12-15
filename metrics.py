"""Сводка эксперимента по журналам Kafka и приложения."""
import json
from datetime import datetime
from pathlib import Path


def summarize():
    sessions = []
    for line in Path("logs/decision.log").read_text().splitlines():
        fields = line.split()
        if len(fields) < 3 or "T" not in fields[0]:
            continue
        stamp = datetime.fromisoformat(fields[0])
        if fields[1:] == ["decision", "started"]:
            sessions.append({"start": stamp, "commits": [], "reads": []})
        elif fields[1] == "read":
            sessions[-1]["reads"].append(int(fields[2]))
        elif fields[1] == "committed":
            sessions[-1]["end"] = stamp
            sessions[-1]["commits"].append(int(fields[2]))

    first, second = sessions
    commits = first["commits"] + second["commits"]
    assert commits == list(range(1, 151))
    resumed = second["reads"][0]
    assert resumed == first["commits"][-1]
    wall = (second["end"] - first["start"]).total_seconds()
    active = sum((s["end"] - s["start"]).total_seconds() for s in sessions)
    events = Path("logs/restart.log").read_text().splitlines()
    def event_time(label):
        return datetime.fromisoformat(next(line.split()[0] for line in events if line.endswith(label)))

    return {
        "committed_before_kill": resumed, "first_offset_after_restart": resumed,
        "pause_seconds": (event_time("starting decision") - event_time("SIGKILL completed")).total_seconds(),
        "elapsed_seconds": round(wall, 3), "active_seconds": round(active, 3),
        "per_minute_including_pause": round(len(commits) * 60 / wall, 2),
        "per_minute_while_running": round(len(commits) * 60 / active, 2),
    }


if __name__ == "__main__":
    print(json.dumps(summarize(), indent=2))
