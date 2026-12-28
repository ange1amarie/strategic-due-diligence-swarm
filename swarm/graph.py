"""Connects the agents with LangGraph.

lead_strategist -> financial_analyst, market_analyst, risk_analyst, web_context (in parallel)

LangGraph stops the whole run if a step raises an error, so each step catches its
own errors and records them. One failed agent leaves the others' work intact.
"""
import operator
import time
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph

from . import agents, financial_analyst, web_context
from .findings import AgentRun
from .model import CostLimitReached, NotConfigured


class State(TypedDict, total=False):
    brief: str
    facts: Any
    filing: Any
    questions: dict
    findings: Annotated[list, operator.add]   # the shared record
    rejected: Annotated[list, operator.add]
    runs: Annotated[list, operator.add]


def _guard(name, work, on_failure=None):
    def step(state):
        started = time.monotonic()
        status, detail = "ok", ""
        try:
            update = work(state)
        except (NotConfigured, CostLimitReached) as error:
            update, status, detail = {}, "not run", str(error)
        except Exception as error:   # any failure is recorded, never hidden
            update, status, detail = {}, "failed", f"{type(error).__name__}: {error}"
        if status != "ok" and on_failure:
            update = on_failure()
        return {**update, "runs": [AgentRun(name, status, round(time.monotonic() - started, 2), detail)]}
    return step


def _filing(state):
    if state.get("filing") is None:
        raise RuntimeError("the annual report could not be loaded")
    return state["filing"]


def build(model):
    def lead(state):
        return {"questions": agents.lead_strategist(model, state["brief"], _filing(state))}

    def financial(state):
        return {"findings": financial_analyst.analyze(state["facts"])}

    def analyst(role):
        def work(state):
            found, rejected = agents.analyst(model, role, state["questions"][role], _filing(state))
            return {"findings": found, "rejected": rejected}
        return work

    def web(state):
        found, rejected = web_context.gather(model, _filing(state))
        return {"findings": found, "rejected": rejected}

    graph = StateGraph(State)
    graph.add_node("lead_strategist", _guard(
        "lead_strategist", lead, lambda: {"questions": agents.standard_questions()}))
    graph.add_node("financial_analyst", _guard("financial_analyst", financial))
    graph.add_node("web_context", _guard("web_context", web))
    graph.add_edge(START, "lead_strategist")
    for role in agents.ROLES:
        graph.add_node(role, _guard(role, analyst(role)))
    for role in ["financial_analyst", *agents.ROLES, "web_context"]:
        graph.add_edge("lead_strategist", role)
        graph.add_edge(role, END)
    return graph.compile()
