
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

from app.config import settings


def create_support_agent():
    """
    Creates the Gemini-powered customer support model.
    """

    settings.validate_provider()

    if settings.model_provider.lower() != "google":
        raise ValueError(
            "Resolvia AI currently uses Google Gemini."
        )

    model = ChatGoogleGenerativeAI(
        model=settings.model_name,
        google_api_key=settings.google_api_key,
        temperature=0.3
    )

    return model


def get_customer_support_response(message: str) -> str:
    """
    Accepts a customer message and returns an AI response.
    """

    if not message or not message.strip():
        return "Please enter a customer support message."

    model = create_support_agent()

    system_prompt = """
    You are the Customer Support Agent of Resolvia AI.

    Your responsibilities:
    1. Understand customer questions.
    2. Respond politely and professionally.
    3. Help customers with order and refund-related questions.
    4. Ask for an order ID when necessary.
    5. Never invent order details, refund statuses, or customer information.
    6. Never claim that a refund has been processed unless the system confirms it.

    If you do not have enough information, ask the customer for clarification.
    """

    response = model.invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=message)
    ])

    return str(response.content)
