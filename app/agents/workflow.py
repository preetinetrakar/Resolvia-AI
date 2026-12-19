
from typing import TypedDict, Optional, Any
from langgraph.graph import StateGraph, START, END

from app.agents.supervisor_agent import classify_customer_request
from app.agents.customer_support_agent import get_customer_support_response
from app.agents.policy_agent import get_policy_response
from app.agents.refund_agent import process_refund_request


class ResolviaState(TypedDict):
    message: str
    category: Optional[str]
    customer_id: Optional[int]
    order_id: Optional[int]
    requested_amount: Optional[float]
    result: Optional[Any]


def supervisor_node(state):
    return {
        "category": classify_customer_request(state["message"])
    }


def customer_support_node(state):
    return {
        "result": get_customer_support_response(state["message"])
    }


def policy_node(state):
    return {
        "result": get_policy_response(state["message"])
    }


def refund_node(state):
    customer_id = state.get("customer_id")
    order_id = state.get("order_id")

    if customer_id is None or order_id is None:
        return {
            "result": (
                "Please provide your order ID to check "
                "refund eligibility."
            )
        }

    return {
        "result": process_refund_request(
            customer_id=customer_id,
            order_id=order_id,
            requested_amount=state.get("requested_amount")
        )
    }


def route_request(state):
    category = state.get("category")

    if category == "policy":
        return "policy"

    if category == "refund":
        return "refund"

    return "customer_support"


def build_workflow():
    graph = StateGraph(ResolviaState)

    graph.add_node("supervisor", supervisor_node)
    graph.add_node("customer_support", customer_support_node)
    graph.add_node("policy", policy_node)
    graph.add_node("refund", refund_node)

    graph.add_edge(START, "supervisor")

    graph.add_conditional_edges(
        "supervisor",
        route_request,
        {
            "policy": "policy",
            "refund": "refund",
            "customer_support": "customer_support"
        }
    )

    for node in ["policy", "refund", "customer_support"]:
        graph.add_edge(node, END)

    return graph.compile()


resolvia_workflow = build_workflow()


def run_resolvia(
    message,
    customer_id=None,
    order_id=None,
    requested_amount=None
):
    return resolvia_workflow.invoke({
        "message": message,
        "category": None,
        "customer_id": customer_id,
        "order_id": order_id,
        "requested_amount": requested_amount,
        "result": None
    })
