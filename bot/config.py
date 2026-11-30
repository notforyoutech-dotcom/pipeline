from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"            # served by GitHub Pages
OUTPUT = DOCS / "output"        # carousel images
DATA = ROOT / "data"
QUEUE_FILE = DOCS / "queue.json"


def load_config() -> dict:
    with open(ROOT / "config.yaml") as f:
        return yaml.safe_load(f)
