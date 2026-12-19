
from mcp.server.fastmcp import FastMCP

from app.database.operations import (
    get_customer_by_email,
    get_order_by_id,
    get_customer_orders
)

mcp = FastMCP("Resolvia AI")


@mcp.tool()
def health_check() -> str:
    """Check whether the MCP server is running."""
    return "Resolvia AI MCP Server is running successfully!"


@mcp.tool()
def lookup_customer(email: str) -> dict:
    """Find customer details using email."""
    try:
        customer = get_customer_by_email(email)

        if not customer:
            return {
                "success": False,
                "message": "Customer not found."
            }

        return {
            "success": True,
            "customer_id": customer.customer_id,
            "name": customer.name,
            "email": customer.email
        }

    except Exception as error:
        return {"success": False, "message": str(error)}


@mcp.tool()
def lookup_order(order_id: int) -> dict:
    """Retrieve order information using order ID."""
    try:
        order = get_order_by_id(order_id)

        if not order:
            return {
                "success": False,
                "message": "Order not found."
            }

        return {
            "success": True,
            "order_id": order.order_id,
            "customer_id": order.customer_id,
            "product": order.product,
            "amount": float(order.amount),
            "status": order.status
        }

    except Exception as error:
        return {"success": False, "message": str(error)}


@mcp.tool()
def list_customer_orders(customer_id: int) -> dict:
    """Retrieve all orders belonging to a customer."""
    try:
        orders = get_customer_orders(customer_id)

        return {
            "success": True,
            "customer_id": customer_id,
            "total_orders": len(orders),
            "orders": [
                {
                    "order_id": order.order_id,
                    "product": order.product,
                    "amount": float(order.amount),
                    "status": order.status
                }
                for order in orders
            ]
        }

    except Exception as error:
        return {"success": False, "message": str(error)}


@mcp.tool()
def request_refund(
    customer_id: int,
    order_id: int,
    requested_amount: float = None
) -> dict:
    """Submit a refund request after validating eligibility."""
    from app.agents.refund_agent import process_refund_request

    try:
        return process_refund_request(
            customer_id=customer_id,
            order_id=order_id,
            requested_amount=requested_amount
        )

    except Exception as error:
        return {"success": False, "message": str(error)}


if __name__ == "__main__":
    mcp.run(transport="stdio")
