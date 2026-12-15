import json
from pathlib import Path

from storage import catalog
from common import send, sender, timestamp


def select_batch():
    cat = catalog()
    silver = cat.load_table("silver.devops")
    bronze = cat.load_table("bronze.vacancies")
    rows = silver.scan(selected_fields=("vacancy_id", "title", "published_at")).to_arrow().to_pylist()
    rows.sort(key=lambda r: (r["published_at"], r["vacancy_id"]), reverse=True)

    # В Silver нет описания. Читаем из Bronze только два нужных поля.
    ids = {str(r["vacancy_id"]) for r in rows}
    descriptions = {}
    scan = bronze.scan(selected_fields=("vacancy_id", "description"))
    for batch in scan.to_arrow_batch_reader():
        for row in batch.to_pylist():
            if row["vacancy_id"] in ids:
                descriptions[int(row["vacancy_id"])] = row["description"]

    selected, seen = [], set()
    for row in rows:
        description = descriptions[row["vacancy_id"]]
        if description in seen:
            continue
        seen.add(description)
        selected.append({"vacancy_id": row["vacancy_id"], "name": row["title"],
                         "description": description, "published_at": str(row["published_at"])})
        if len(selected) == 150:
            break
    if len(selected) != 150:
        raise ValueError("Too few unique descriptions")
    print("silver_rows", len(rows), "silver_snapshot", silver.current_snapshot().snapshot_id,
          "bronze_snapshot", bronze.current_snapshot().snapshot_id)
    return selected


if __name__ == "__main__":
    batch = select_batch()
    client = sender()
    manifest = []
    for row in batch:
        published = row.pop("published_at")
        row["sent_at"] = timestamp()
        send(client, "vacancies", row)
        manifest.append({"vacancy_id": row["vacancy_id"], "published_at": published})
    Path("results/selection.json").write_text(json.dumps(manifest, indent=2))
    print(timestamp(), "sent", len(manifest))
