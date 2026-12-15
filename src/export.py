import json
from pathlib import Path

from storage import catalog
from common import TABLE


def main():
    table = catalog().load_table(TABLE)
    rows = table.scan().to_arrow().to_pylist()
    expected = json.loads(Path("results/selection.json").read_text())
    ids = {r["vacancy_id"] for r in rows}
    assert ids == {r["vacancy_id"] for r in expected}
    assert len(rows) == len(ids) == len(expected) == 150
    for row in rows:
        assert row["grade"] in {"junior", "middle", "senior", "lead", "unknown"}
        assert row["work_format"] in {"офис", "гибрид", "удалённо", "не указано"}
    rows.sort(key=lambda r: r["vacancy_id"])
    Path("results/answers.jsonl").write_text(
        "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    print(TABLE, "snapshot", table.current_snapshot().snapshot_id,
          "rows", len(rows), "unique", len(ids), "missing 0 extra 0 duplicates 0")


if __name__ == "__main__":
    main()
