"""Converte a saída do modelo de linguagem em proposta. O modelo só propõe."""
import json

from .domain import Proposal, parse_proposal


def from_model_output(text: str) -> Proposal:
    start, end = text.find("{"), text.rfind("}")
    return parse_proposal(json.loads(text[start : end + 1]))
