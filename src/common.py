import json
from datetime import datetime, timezone

from confluent_kafka import Consumer, KafkaException, Producer

TABLE = "streaming.devops_answers"


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def sender():
    return Producer({"bootstrap.servers": "kafka:9092", "enable.idempotence": True,
                     "message.timeout.ms": 30000})


def send(client, topic, row):
    errors = []
    client.produce(topic, key=str(row["vacancy_id"]), value=json.dumps(row, ensure_ascii=False),
                   on_delivery=lambda err, msg: errors.append(err) if err else None)
    if client.flush(35) or errors:
        raise RuntimeError(f"Delivery to {topic}: {errors}")


def reader(topic, group):
    client = Consumer({"bootstrap.servers": "kafka:9092", "group.id": group,
                       "enable.auto.commit": False, "auto.offset.reset": "earliest"})
    client.subscribe([topic])
    return client


def receive(client):
    msg = client.poll(1)
    if msg is not None and msg.error():
        raise KafkaException(msg.error())
    return msg
