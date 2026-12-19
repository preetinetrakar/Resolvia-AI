
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.messages import SystemMessage, HumanMessage

from app.config import settings


def create_supervisor_model():
    """Create the Gemini model for request classification."""

    settings.validate_provider()

    if settings.model_provider.lower() != "google":
        raise ValueError("Supervisor currently requires Google Gemini.")

    return ChatGoogleGenerativeAI(
        model=settings.model_name,
        google_api_key=settings.google_api_key,
    )


def classify_customer_request(message: str) -> str:
    """
    Classify a customer message into one of three agents:
    customer_support, policy, or refund.
    """

    if not message or not message.strip():
        return "customer_support"

    model = create_supervisor_model()

    system_prompt = """
    You are the Supervisor Agent of Resolvia AI.

    Classify the customer's message into exactly ONE category:

    customer_support:
    General questions, order enquiries, delivery issues,
    complaints, and account assistance.

    policy:
    Questions about refund rules, eligibility,
    return conditions, and company policies.

    refund:
    Requests to initiate, check, or discuss a specific refund.

    Return ONLY one of these exact labels:
    customer_support
    policy
    refund

    Do not provide explanations.
    """

    response = model.invoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=message)
    ])

    content = response.content

    if isinstance(content, list):
        content = " ".join(
            item["text"]
            for item in content
            if isinstance(item, dict) and item.get("type") == "text"
        )

    category = str(content).strip().lower()

    if "refund" in category:
        return "refund"

    if "policy" in category:
        return "policy"

    return "customer_support"
