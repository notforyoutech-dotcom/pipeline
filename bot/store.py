import json
from .config import QUEUE_FILE


def load() -> list[dict]:
    if not QUEUE_FILE.exists():
        return []
    return json.loads(QUEUE_FILE.read_text())


def save(items: list[dict]) -> None:
    QUEUE_FILE.parent.mkdir(parents=True, exist_ok=True)
    QUEUE_FILE.write_text(json.dumps(items, indent=2))


def by_status(status: str) -> list[dict]:
    return [i for i in load() if i["status"] == status]
