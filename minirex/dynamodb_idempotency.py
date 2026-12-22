"""Armazenamento distribuído de consumo de recibos usando DynamoDB.

A gravação condicional impede que instâncias concorrentes reivindiquem
o mesmo recibo. UNKNOWN exige conciliação com o provedor; não significa
que o efeito financeiro ocorreu ou deixou de ocorrer.
"""
import time


class DynamoDBIdempotencyStore:
    def __init__(self, table, retention_seconds: int = 30 * 24 * 60 * 60):
        self.table = table
        self.retention_seconds = retention_seconds

    def claim(self, receipt_id: str, action_hash: str) -> bool:
        now = int(time.time())
        try:
            self.table.put_item(
                Item={
                    "receipt_id": receipt_id,
                    "action_hash": action_hash,
                    "status": "IN_PROGRESS",
                    "created_at": now,
                    "updated_at": now,
                    "expires_at": now + self.retention_seconds,
                },
                ConditionExpression="attribute_not_exists(receipt_id)",
            )
            return True
        except Exception as exc:
            response = getattr(exc, "response", {})
            code = response.get("Error", {}).get("Code")
            if code == "ConditionalCheckFailedException":
                return False
            raise

    def mark_unknown(self, receipt_id: str) -> None:
        self._set_status(receipt_id, "UNKNOWN")

    def mark_completed(self, receipt_id: str) -> None:
        self._set_status(receipt_id, "COMPLETED")

    def _set_status(self, receipt_id: str, status: str) -> None:
        self.table.update_item(
            Key={"receipt_id": receipt_id},
            UpdateExpression="SET #status = :status, updated_at = :updated",
            ConditionExpression="#status = :in_progress",
            ExpressionAttributeNames={"#status": "status"},
            ExpressionAttributeValues={
                ":status": status,
                ":updated": int(time.time()),
                ":in_progress": "IN_PROGRESS",
            },
        )

    def get_state(self, receipt_id: str):
        response = self.table.get_item(
            Key={"receipt_id": receipt_id},
            ConsistentRead=True,
        )
        return response.get("Item")
