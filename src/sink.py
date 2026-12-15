import json
import time

import pyarrow as pa
from storage import catalog
from common import TABLE, reader, receive, timestamp

SCHEMA = pa.schema([("vacancy_id", pa.int64()), ("grade", pa.string()),
                    ("work_format", pa.string()), ("model", pa.string()),
                    ("answered_at", pa.string())])


def main():
    cat = catalog()
    cat.create_namespace_if_not_exists("streaming")
    table = cat.create_table_if_not_exists(TABLE, schema=SCHEMA)
    seen = set(table.scan(selected_fields=("vacancy_id",)).to_arrow().column(0).to_pylist())
    client = reader("answers", "devops-sink")
    pending = {}
    last = None
    flushed = time.monotonic()
    try:
        while True:
            msg = receive(client)
            if msg is not None:
                last = msg
                row = json.loads(msg.value())
                if row["vacancy_id"] not in seen:
                    pending.setdefault(row["vacancy_id"], row)
            if last is None or (len(pending) < 10 and time.monotonic() - flushed < 5):
                continue
            if pending:
                table.append(pa.Table.from_pylist(list(pending.values()), schema=SCHEMA))
                seen.update(pending)
                pending.clear()
            # Offset одной партиции подтверждается после коммита Iceberg.
            client.commit(message=last, asynchronous=False)
            print(timestamp(), "rows", len(seen), "next_offset", last.offset() + 1)
            last = None
            flushed = time.monotonic()
    finally:
        client.close()


if __name__ == "__main__":
    main()
