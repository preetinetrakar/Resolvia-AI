
import json
import re

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

from app.config import settings

from app.agents.mcp_tool_client import (
    get_available_mcp_tools,
    call_mcp_tool
)

from app.agents.refund_confirmation import (
    create_pending_confirmation,
    consume_pending_confirmation
)


SYSTEM_PROMPT = """
You are Resolvia AI, an intelligent customer support assistant.

Your responsibilities:
1. Understand customer requests.
2. Retrieve customer and order information using MCP tools.
3. Retrieve all orders using list_customer_orders.
4. Help customers request refunds.
5. Never invent customer, order, or refund information.
6. Explain results in simple, friendly language.
7. Ask for missing information.
8. Never approve or reject refunds.
9. Never claim that money has been transferred.

Refund rules:
- A customer must provide their customer ID and order ID.
- Ask for missing information.
- Explain that refund requests require administrator approval.
- Always ask for explicit customer confirmation.
- Never treat a refund request itself as confirmation.
- Never approve or reject a refund.
"""


def create_gemini_model():

    if settings.model_provider.lower() != "google":
        raise ValueError(
            "Resolvia AI requires the Google Gemini provider."
        )

    return ChatGoogleGenerativeAI(
        model=settings.model_name,
        google_api_key=settings.google_api_key
    )


def extract_response_text(content) -> str:

    if isinstance(content, str):
        return content.strip()

    if isinstance(content, list):

        text_parts = []

        for item in content:

            if isinstance(item, dict):
                if item.get("type") == "text":
                    text_parts.append(item.get("text", ""))

            elif isinstance(item, str):
                text_parts.append(item)

        return "\n".join(text_parts).strip()

    return str(content).strip()


def parse_gemini_decision(response_text: str):

    response_text = response_text.strip()

    response_text = re.sub(
        r"^```(?:json)?\s*|\s*```$",
        "",
        response_text,
        flags=re.IGNORECASE
    ).strip()

    start = response_text.find("{")
    end = response_text.rfind("}")

    if start == -1 or end == -1:
        return None

    try:
        return json.loads(response_text[start:end + 1])

    except json.JSONDecodeError:
        return None


async def explain_tool_result(
    model,
    message: str,
    tool_name: str,
    tool_result
) -> str:

    response = model.invoke([
        SystemMessage(
            content=(
                "You are Resolvia AI. Explain the supplied MCP tool "
                "result clearly. Use only the actual result. "
                "If a refund is pending approval, explicitly say "
                "it is awaiting administrator approval. "
                "Never claim that money has been transferred."
            )
        ),
        HumanMessage(
            content=(
                f"Customer request: {message}\n"
                f"Tool used: {tool_name}\n"
                f"Tool result: {tool_result}"
            )
        )
    ])

    return extract_response_text(response.content)


async def run_gemini_tool_agent(
    message: str,
    confirmation_id: str = None
) -> str:

    if not message or not message.strip():
        return "Please enter your question."

    model = create_gemini_model()

    # -----------------------------------------
    # STEP 1: HANDLE REFUND CONFIRMATION
    # -----------------------------------------

    if confirmation_id is not None:

        if (
            not isinstance(confirmation_id, str)
            or not confirmation_id.strip()
        ):
            return "Invalid refund confirmation."

        pending = consume_pending_confirmation(
            confirmation_id
        )

        if pending is None:
            return (
                "This refund confirmation is invalid, expired, "
                "or has already been used. Please start a new request."
            )

        refund_arguments = {
            "customer_id": pending["customer_id"],
            "order_id": pending["order_id"]
        }

        if pending["requested_amount"] is not None:
            refund_arguments["requested_amount"] = (
                pending["requested_amount"]
            )

        try:

            tool_result = await call_mcp_tool(
                "request_refund",
                refund_arguments
            )

        except Exception as error:

            return (
                "Unable to submit the refund request: "
                f"{str(error)}"
            )

        return await explain_tool_result(
            model,
            message,
            "request_refund",
            tool_result
        )

    # -----------------------------------------
    # STEP 2: DISCOVER MCP TOOLS
    # -----------------------------------------

    available_tools = await get_available_mcp_tools()

    allowed_tools = {
        "health_check",
        "lookup_customer",
        "lookup_order",
        "list_customer_orders"
    }

    tools = [
        tool for tool in available_tools
        if tool["name"] in allowed_tools
    ]

    tool_descriptions = "\n".join(
        f"- {tool['name']}: {tool['description']}"
        for tool in tools
    )

    # -----------------------------------------
    # STEP 3: GEMINI DECISION
    # -----------------------------------------

    prompt = f"""
{SYSTEM_PROMPT}

Available MCP tools:
{tool_descriptions}

Return ONLY valid JSON.

For a normal response:

{{
    "action": "answer",
    "message": "Your response"
}}

For customer lookup:

{{
    "action": "tool",
    "tool_name": "lookup_customer",
    "arguments": {{
        "email": "customer@example.com"
    }}
}}

For order lookup:

{{
    "action": "tool",
    "tool_name": "lookup_order",
    "arguments": {{
        "order_id": 1
    }}
}}

For listing customer orders:

{{
    "action": "tool",
    "tool_name": "list_customer_orders",
    "arguments": {{
        "customer_id": 1
    }}
}}

For a refund request:

{{
    "action": "confirm_refund",
    "message": "Please confirm your refund request.",
    "arguments": {{
        "customer_id": 1,
        "order_id": 108,
        "requested_amount": null
    }}
}}

Rules:
- Only use available tools.
- Never invent customer IDs or order IDs.
- Ask for missing refund information.
- Never execute a refund directly.
- Always use confirm_refund for refund requests.
- Never call a refund approval or rejection tool.
- Use exact tool names.
- Use list_customer_orders when a customer asks to see all orders.
- Use actual customer information returned by lookup_customer.
- Never assume an email address belongs to the authenticated user.
"""

    first_response = model.invoke([
        SystemMessage(content=prompt),
        HumanMessage(content=message)
    ])

    response_text = extract_response_text(
        first_response.content
    )

    decision = parse_gemini_decision(response_text)

    if decision is None:

        return (
            response_text
            if response_text
            else "Sorry, I couldn't generate a response."
        )

    if not isinstance(decision, dict):
        return "Invalid response received from Gemini."

    action = decision.get("action")

    # -----------------------------------------
    # STEP 4: NORMAL RESPONSE
    # -----------------------------------------

    if action == "answer":

        return str(
            decision.get(
                "message",
                "How can I help you?"
            )
        )

    # -----------------------------------------
    # STEP 5: REFUND CONFIRMATION
    # -----------------------------------------

    if action == "confirm_refund":

        arguments = decision.get("arguments", {})

        if not isinstance(arguments, dict):
            return "Invalid refund details."

        customer_id = arguments.get("customer_id")
        order_id = arguments.get("order_id")
        requested_amount = arguments.get("requested_amount")

        if (
            not isinstance(customer_id, int)
            or isinstance(customer_id, bool)
            or not isinstance(order_id, int)
            or isinstance(order_id, bool)
        ):
            return "Valid customer ID and order ID are required."

        if requested_amount is not None:

            if (
                isinstance(requested_amount, bool)
                or not isinstance(requested_amount, (int, float))
                or requested_amount <= 0
            ):
                return "The requested refund amount must be positive."

        confirmation_id = create_pending_confirmation(
            customer_id=customer_id,
            order_id=order_id,
            requested_amount=requested_amount
        )

        confirmation_message = str(
            decision.get(
                "message",
                "Please confirm your refund request."
            )
        )

        return (
            f"{confirmation_message}\n\n"
            "No refund has been submitted yet.\n"
            "To confirm, the application must send this confirmation ID "
            "back to the server:\n"
            f"{confirmation_id}"
        )

    # -----------------------------------------
    # STEP 6: READ-ONLY TOOL EXECUTION
    # -----------------------------------------

    if action != "tool":
        return "I could not understand the requested action."

    tool_name = decision.get("tool_name")
    arguments = decision.get("arguments", {})

    if tool_name not in allowed_tools:
        return "This action is not permitted."

    if not isinstance(arguments, dict):
        return "Invalid tool arguments."

    if tool_name == "lookup_customer":

        if not isinstance(arguments.get("email"), str):
            return "A valid customer email is required."

    elif tool_name == "lookup_order":

        order_id = arguments.get("order_id")

        if (
            not isinstance(order_id, int)
            or isinstance(order_id, bool)
        ):
            return "A valid order ID is required."

    elif tool_name == "list_customer_orders":

        customer_id = arguments.get("customer_id")

        if (
            not isinstance(customer_id, int)
            or isinstance(customer_id, bool)
        ):
            return "A valid customer ID is required."

    # -----------------------------------------
    # STEP 7: EXECUTE MCP TOOL
    # -----------------------------------------

    try:

        tool_result = await call_mcp_tool(
            tool_name,
            arguments
        )

    except Exception as error:

        return (
            f"Unable to execute the requested tool: {str(error)}"
        )

    return await explain_tool_result(
        model,
        message,
        tool_name,
        tool_result
    )
