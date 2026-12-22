"""Publicação de eventos para fan-out AWS SNS -> filas SQS independentes.

O tópico SNS e suas duas assinaturas SQS são provisionados por
infra/aws-observer.yaml. Este módulo recebe um cliente boto3 SNS já
configurado pelo chamador; credenciais não são lidas de arquivos do projeto.
"""
import json


def publish_event(sns_client, topic_arn: str, event: dict) -> str:
    if not isinstance(topic_arn, str) or not topic_arn.startswith("arn:aws:sns:"):
        raise ValueError("Topic ARN inválido.")
    if not isinstance(event, dict):
        raise TypeError("O evento deve ser um objeto.")

    response = sns_client.publish(
        TopicArn=topic_arn,
        Message=json.dumps(
            event,
            separators=(",", ":"),
            ensure_ascii=False,
        ),
        MessageAttributes={
            "event_type": {
                "DataType": "String",
                "StringValue": "payment.lifecycle",
            }
        },
    )
    message_id = response.get("MessageId")
    if not isinstance(message_id, str) or not message_id:
        raise RuntimeError("SNS não retornou MessageId.")
    return message_id
