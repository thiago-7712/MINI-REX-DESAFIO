import json
import pathlib

DEFAULT_PATH = pathlib.Path(__file__).resolve().parent.parent / "policy.json"


def load_policy(path=DEFAULT_PATH) -> dict:
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return {}
