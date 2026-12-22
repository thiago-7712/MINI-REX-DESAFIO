"""Consumidor AWS do Observer: SQS -> S3.

O chamador fornece clientes boto3 e a URL da fila exclusiva do Observer.
A mensagem só é removida da fila depois que a evidência foi gravada.
"""
import hashlib
import json


def process_observer_record(record, sqs_client, s3_client, queue_url, bucket):
    message_id = record["messageId"]
    receipt_handle = record["receiptHandle"]
    event = json.loads(record["body"])

    if not isinstance(event, dict):
        raise ValueError("Evento do Observer deve ser um objeto JSON.")

    body = json.dumps(
        event,
        separators=(",", ":"),
        ensure_ascii=False,
        sort_keys=True,
    ).encode("utf-8")
    digest = hashlib.sha256(body).hexdigest()
    object_key = f"observer-evidencias/{message_id}.json"

    # S3 versioning registra uma nova versão caso a mensagem seja entregue
    # novamente após um timeout entre PutObject e DeleteMessage.
    s3_client.put_object(
        Bucket=bucket,
        Key=object_key,
        Body=body,
        ContentType="application/json",
        ServerSideEncryption="AES256",
        Metadata={"sha256": digest},
    )

    # Só confirma a mensagem depois da persistência da evidência.
    sqs_client.delete_message(
        QueueUrl=queue_url,
        ReceiptHandle=receipt_handle,
    )
    return {"message_id": message_id, "object_key": object_key, "sha256": digest}


def handle_sqs_event(event, sqs_client, s3_client, queue_url, bucket):
    """Processa records de um evento SQS; falhas permanecem para retry/DLQ."""
    results = []
    for record in event.get("Records", []):
        results.append(
            process_observer_record(
                record,
                sqs_client,
                s3_client,
                queue_url,
                bucket,
            )
        )
    return results
