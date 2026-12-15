"""Запуск опыта из каталога проекта на новом стенде."""
import re
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

LOG = Path("logs")


def compose(*args):
    run = subprocess.run(["docker", "compose", *args], stdout=subprocess.PIPE,
                         stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
    if run.returncode:
        raise RuntimeError(run.stdout)
    return run.stdout


def record(name, text):
    (LOG / name).write_text(text, encoding="utf-8")


def event(text):
    line = f"{datetime.now(timezone.utc).isoformat()} {text}"
    with (LOG / "restart.log").open("a", encoding="utf-8") as stream:
        print(line, file=stream)
    print(line, flush=True)


def wait_for(service, pattern, seconds=250):
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        log = compose("logs", "--no-color", "--no-log-prefix", service)
        if re.search(pattern, log, re.M):
            return
        time.sleep(1)
    raise RuntimeError(log[-2000:])


def group(label):
    output = compose("exec", "-T", "kafka", "kafka-consumer-groups", "--bootstrap-server",
                     "kafka:9092", "--describe", "--group", "devops-decision")
    event(label)
    with (LOG / "lag.log").open("a", encoding="utf-8") as stream:
        print(label, output, sep="\n", file=stream)


def main():
    LOG.mkdir(exist_ok=True)
    Path("results").mkdir(exist_ok=True)
    if (LOG / "restart.log").exists():
        raise SystemExit("Use a fresh experiment directory and an empty stream table.")
    compose("build", "producer")
    existing = compose("run", "--rm", "producer", "-c",
                       "from storage import catalog; from common import TABLE; "
                       "c=catalog(); print('occupied' if ('streaming',) in c.list_namespaces() "
                       "and c.table_exists(TABLE) else 'available')")
    if existing.strip().splitlines()[-1] != "available":
        raise SystemExit("The answers table already exists. Use a fresh lab6 catalog and warehouse.")
    compose("up", "-d", "--wait", "kafka")
    topics = []
    for name in ("vacancies", "answers"):
        topics.append(compose("exec", "-T", "kafka", "kafka-topics", "--bootstrap-server",
                              "kafka:9092", "--create", "--topic", name, "--partitions", "1",
                              "--replication-factor", "1"))
    record("topics.log", "".join(topics))
    record("producer.log", compose("run", "--rm", "producer"))
    compose("up", "-d", "backend", "sink", "decision")
    wait_for("decision", r" committed 20$")
    group("running")
    wait_for("decision", r" committed 74$")
    compose("kill", "-s", "SIGKILL", "decision")
    event("SIGKILL completed")
    group("paused")
    time.sleep(120)
    group("before restart")
    event("starting decision")
    compose("start", "decision")
    wait_for("sink", r" rows 150 ")
    wait_for("decision", r" committed 150$")
    group("finished")
    for service in ("decision", "sink"):
        record(service + ".log", compose("logs", "--no-color", "--no-log-prefix", service))
    record("verify.log", compose("run", "--rm", "producer", "export.py"))
    print((LOG / "verify.log").read_text(encoding="utf-8"))
    compose("stop", "decision", "sink", "backend", "kafka")


if __name__ == "__main__":
    main()
