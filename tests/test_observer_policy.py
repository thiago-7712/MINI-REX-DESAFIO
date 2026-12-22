import json
from pathlib import Path


POLICY_PATH = (
    Path(__file__).resolve().parents[1]
    / "infra"
    / "observer-role-policy.json"
)


def load_policy():
    with POLICY_PATH.open(encoding="utf-8") as file:
        return json.load(file)


def get_actions(statement):
    actions = statement["Action"]
    return set(actions if isinstance(actions, list) else [actions])


def test_policy_usa_somente_permissoes_minimas():
    policy = load_policy()

    expected_actions = {
        "sqs:ReceiveMessage",
        "sqs:DeleteMessage",
        "sqs:ChangeMessageVisibility",
        "sqs:GetQueueAttributes",
        "s3:PutObject",
    }

    actual_actions = set()

    for statement in policy["Statement"]:
        assert statement["Effect"] == "Allow"
        actual_actions.update(get_actions(statement))

    assert actual_actions == expected_actions


def test_sqs_esta_restrito_a_fila_do_observer():
    policy = load_policy()

    sqs_statements = [
        statement
        for statement in policy["Statement"]
        if any(action.startswith("sqs:") for action in get_actions(statement))
    ]

    assert len(sqs_statements) == 1

    statement = sqs_statements[0]

    assert get_actions(statement) == {
        "sqs:ReceiveMessage",
        "sqs:DeleteMessage",
        "sqs:ChangeMessageVisibility",
        "sqs:GetQueueAttributes",
    }

    resource_parts = statement["Resource"].split(":")

    assert resource_parts[:3] == ["arn", "aws", "sqs"]
    assert resource_parts[3] == "sa-east-1"
    assert resource_parts[4] not in ("", "*")
    assert resource_parts[5] == "minirex-observer"


def test_s3_permite_gravacao_apenas_no_prefixo_de_evidencias():
    policy = load_policy()

    s3_statements = [
        statement
        for statement in policy["Statement"]
        if any(action.startswith("s3:") for action in get_actions(statement))
    ]

    assert len(s3_statements) == 1

    statement = s3_statements[0]

    assert get_actions(statement) == {"s3:PutObject"}

    resource = statement["Resource"]
    prefix = "arn:aws:s3:::"

    assert resource.startswith(prefix)

    bucket_and_path = resource[len(prefix):]

    assert bucket_and_path.endswith("/observer-evidencias/*")

    bucket_name = bucket_and_path.split("/", 1)[0]

    assert bucket_name
    assert bucket_name != "*"


def test_politica_nao_utiliza_resource_global():
    policy = load_policy()

    for statement in policy["Statement"]:
        assert statement["Resource"] != "*"
