from minirex.dynamodb_idempotency import DynamoDBIdempotencyStore
from minirex.domain import parse_proposal
from minirex.ledger import ProviderTimeout, SandboxLedger
from minirex.pep import Pep
from minirex.receipt import issue


class ConditionalFailure(Exception):
    def __init__(self):
        self.response = {"Error": {"Code": "ConditionalCheckFailedException"}}


class FakeTable:
    def __init__(self):
        self.items = {}

    def put_item(self, Item, ConditionExpression):
        key = Item["receipt_id"]
        if key in self.items:
            raise ConditionalFailure()
        self.items[key] = dict(Item)

    def update_item(
        self,
        Key,
        UpdateExpression,
        ConditionExpression,
        ExpressionAttributeNames,
        ExpressionAttributeValues,
    ):
        item = self.items[Key["receipt_id"]]
        assert item["status"] == ExpressionAttributeValues[":in_progress"]
        item["status"] = ExpressionAttributeValues[":status"]
        item["updated_at"] = ExpressionAttributeValues[":updated"]

    def get_item(self, Key, ConsistentRead):
        return {"Item": self.items.get(Key["receipt_id"])}


def test_claim_persistente_impede_reuso_entre_instancias():
    table = FakeTable()
    store = DynamoDBIdempotencyStore(table)

    assert store.claim("receipt-1", "hash-1") is True
    assert store.claim("receipt-1", "hash-1") is False

    store.mark_completed("receipt-1")
    assert store.get_state("receipt-1")["status"] == "COMPLETED"


def test_timeout_registra_estado_unknown_e_nao_repete_em_outra_instancia():
    proposal = parse_proposal({
        "proposal_id": "p-durable-1",
        "beneficiary": "fornecedor-alfa",
        "pix_key": "pix-durable-1",
        "amount": "150.00",
        "purpose": "teste idempotencia persistente",
    })
    receipt = issue(proposal, "ALLOW", "v1")
    table = FakeTable()
    store = DynamoDBIdempotencyStore(table)
    ledger = SandboxLedger(latency_s=0, timeout_after_effect=True)

    first_pep = Pep(ledger, idempotency_store=store)
    try:
        first_pep.execute(receipt, proposal)
        assert False, "O sandbox deveria simular timeout após o efeito."
    except ProviderTimeout:
        pass

    receipt_id = receipt["body"]["receipt_id"]
    assert store.get_state(receipt_id)["status"] == "UNKNOWN"

    second_pep = Pep(ledger, idempotency_store=store)
    assert second_pep.execute(receipt, proposal) == "REJECTED_REPLAY"
    assert len(ledger.effects) == 1
