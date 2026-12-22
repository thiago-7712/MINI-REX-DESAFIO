"""Simulação local da distribuição independente de eventos."""

from copy import deepcopy


def fanout_event(event, primary_queue, observer_queue):
    """Distribui cópias independentes do evento para as duas filas."""

    primary_queue.put(deepcopy(event))
    observer_queue.put(deepcopy(event))
