import json

import pytest

from minirex.aws_event_fanout import publish_event
from minirex.aws_observer import process_observer_record


class FakeSNS:
    def __init__(self):
        self.calls = []

    def publish(self, **kwargs):
        self.calls.append(kwargs)
        return {"MessageId": "sns-message-001"}


class FakeS3:
    def __init__(self, fail=False):
        self.calls = []
        self.fail = fail

    def put_object(self, **kwargs):
        self.calls.append(kwargs)
        if self.fail:
            raise RuntimeError("S3 indisponível")


class FakeSQS:
    def __init__(self):
        self.deleted = []

    def delete_message(self, **kwargs):
        self.deleted.append(kwargs)


def test_publicacao_envia_evento_ao_topico_sns():
    sns = FakeSNS()
    event = {"payment_id": "payment-001", "status": "CONFIRMED"}

    message_id = publish_event(
        sns,
        "arn:aws:sns:sa-east-1:123456789012:minirex-payment-events",
        event,
    )

    assert message_id == "sns-message-001"
    assert json.loads(sns.calls[0]["Message"]) == event


def test_observer_persiste_evidencia_antes_de_remover_mensagem():
    s3 = FakeS3()
    sqs = FakeSQS()
    record = {
        "messageId": "sqs-message-001",
        "receiptHandle": "receipt-001",
        "body": json.dumps({"payment_id": "payment-001", "status": "CONFIRMED"}),
    }

    result = process_observer_record(
        record,
        sqs,
        s3,
        "https://sqs.sa-east-1.amazonaws.com/123456789012/minirex-observer",
        "evidence-bucket",
    )

    assert result["object_key"] == "observer-evidencias/sqs-message-001.json"
    assert s3.calls[0]["ServerSideEncryption"] == "AES256"
    assert len(sqs.deleted) == 1


def test_observer_nao_remove_mensagem_quando_s3_falha():
    s3 = FakeS3(fail=True)
    sqs = FakeSQS()
    record = {
        "messageId": "sqs-message-002",
        "receiptHandle": "receipt-002",
        "body": json.dumps({"payment_id": "payment-002", "status": "CONFIRMED"}),
    }

    with pytest.raises(RuntimeError):
        process_observer_record(
            record,
            sqs,
            s3,
            "https://sqs.sa-east-1.amazonaws.com/123456789012/minirex-observer",
            "evidence-bucket",
        )

    assert sqs.deleted == []
