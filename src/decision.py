import json
from urllib.request import Request, urlopen

from common import reader, receive, send, sender, timestamp


def main():
    source = reader("vacancies", "devops-decision")
    output = sender()
    print(timestamp(), "decision started")
    try:
        while True:
            msg = receive(source)
            if msg is None:
                continue
            row = json.loads(msg.value())
            print(timestamp(), "read", msg.offset(), row["vacancy_id"])
            request = Request("http://backend:8080/classify", data=msg.value(),
                              headers={"Content-Type": "application/json"})
            with urlopen(request, timeout=20) as response:
                labels = json.load(response)
            send(output, "answers", {"vacancy_id": row["vacancy_id"], **labels,
                                     "answered_at": timestamp()})
            source.commit(message=msg, asynchronous=False)
            print(timestamp(), "committed", msg.offset() + 1)
    finally:
        source.close()


if __name__ == "__main__":
    main()
