import json
import pathlib

DEFAULT_PATH = pathlib.Path(__file__).resolve().parent.parent / "policy.json"


def load_policy(path=DEFAULT_PATH) -> dict:
    content = pathlib.Path(path).read_text(encoding="utf-8")

    policy = json.loads(content)

    if not isinstance(policy, dict):
        raise ValueError("A política deve ser um objeto JSON.")

    return policy
