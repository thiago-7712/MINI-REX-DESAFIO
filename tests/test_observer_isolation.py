from queue import Queue

from minirex.event_fanout import fanout_event


def test_observer_consumir_sua_copia_nao_afeta_fila_principal():
    evento = {
        "payment_id": "pagamento-observer-001",
        "status": "CONFIRMED",
        "metadata": {
            "source": "provider",
        },
    }

    primary_queue = Queue()
    observer_queue = Queue()

    fanout_event(evento, primary_queue, observer_queue)

    # Cada fila deve receber uma cópia do evento.
    assert primary_queue.qsize() == 1
    assert observer_queue.qsize() == 1

    # O Observer consome e modifica somente sua própria cópia.
    evento_observer = observer_queue.get_nowait()
    evento_observer["metadata"]["source"] = "observer"

    # A fila do Observer ficou vazia.
    assert observer_queue.empty()

    # A fila principal continua intacta.
    evento_principal = primary_queue.get_nowait()

    assert evento_principal == evento
    assert evento_principal["metadata"]["source"] == "provider"
    assert primary_queue.empty()
