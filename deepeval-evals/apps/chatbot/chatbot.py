"""
chatbot.py
==========
A multi-turn customer-support chatbot with tool calling.

Tools available (same data as agent_plain.py):
  - get_order_status(order_id)   → real-time shipping status from in-memory DB
  - get_refund_policy(category)  → refund rules per product category

Unlike agent_plain.py (which delegates the tool-call loop to LangGraph),
this chatbot manages the loop manually so the full message history — including
tool calls and tool results — is preserved across turns. This is what makes
multi-turn evaluation possible with DeepEval.

chat() returns:
  - reply        : the final assistant text shown to the user
  - history      : updated message history to pass into the next turn
  - tools_called : list of (tool_name, args, result) for this turn

Usage:
    history = []
    reply, history, tools = chat("Where is order ORD-1042?", history)
    reply, history, tools = chat("What about the refund policy?", history)

How to run standalone:
    python -m apps.chatbot.chatbot      (from the deepeval-evals folder)
"""

import os
from dotenv import load_dotenv

load_dotenv()

import json
import openai
from openai import OpenAI
from config import AGENT_MODEL

client = OpenAI(base_url="https://api.groq.com/openai/v1", api_key=os.getenv("GROQ_API_KEY"))

# ----------------------------------------------------------------------------
# In-memory data (same as agent_plain.py)
# ----------------------------------------------------------------------------
from apps.shared_data import ORDERS, REFUND_POLICIES

# ----------------------------------------------------------------------------
# Tool definitions — passed to the OpenAI API
# ----------------------------------------------------------------------------
TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_order_status",
            "description": "Look up the shipping status of a customer order by its ID.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "The order ID, e.g. ORD-1042",
                    }
                },
                "required": ["order_id"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_refund_policy",
            "description": "Return the refund/return policy for a product category.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category": {
                        "type": "string",
                        "description": "Product category, e.g. electronics, clothing, food",
                    }
                },
                "required": ["category"],
            },
        },
    },
]

# ----------------------------------------------------------------------------
# Tool executor
# ----------------------------------------------------------------------------
def _execute_tool(name: str, args: dict) -> str:
    if name == "get_order_status":
        order_id = args.get("order_id", "").upper()
        order = ORDERS.get(order_id)
        if not order:
            return f"No order found with ID {order_id}."
        return f"Order {order_id} is {order['status']}. ETA: {order['eta']}."

    if name == "get_refund_policy":
        category = args.get("category", "").lower()
        policy = REFUND_POLICIES.get(category)
        if not policy:
            return f"No refund policy on file for '{category}'."
        return policy

    return f"Unknown tool: {name}"

# ----------------------------------------------------------------------------
# System prompt
# ----------------------------------------------------------------------------
SYSTEM_PROMPT = """You are a friendly and professional customer-support chatbot \
for ShopEasy, an online retail store.

You have access to two tools:
  - get_order_status : use whenever a customer asks about a specific order
  - get_refund_policy: use whenever a customer asks about returns or refunds

Rules:
- Always use the tools when you have the information needed to call them.
- Be concise and polite.
- Never discuss topics outside of ShopEasy customer support.
- Remember everything the customer tells you in the current conversation.
- When you call get_order_status, always pass the order ID the customer gave.
  If the customer corrected the ID, use the most recent one."""


# ----------------------------------------------------------------------------
# chat() — one user turn, returns reply + updated history + tools used
# ----------------------------------------------------------------------------
def chat(
    user_message: str,
    history: list[dict],
) -> tuple[str, list[dict], list[dict]]:
    """
    Send one user message, handle any tool calls, return the final reply.

    Returns:
        reply        : final assistant text
        history      : updated message list (include in next call)
        tools_called : list of {"name": ..., "args": ..., "result": ...}
                       for all tools the model called this turn
    """
    history = history + [{"role": "user", "content": user_message}]
    tools_called = []

    while True:
        try:
            response = client.chat.completions.create(
                model=AGENT_MODEL,
                messages=[{"role": "system", "content": SYSTEM_PROMPT}] + history,
                tools=TOOLS,
                tool_choice="auto",
                temperature=0,
                max_tokens=700,     # free-tier Qwen: ~1,000 output tokens per minute
                extra_body={"reasoning_format": "parsed"},
            )
        except openai.BadRequestError as err:
            # Groq rejects a bad tool call (unknown tool, missing argument, or a call it cannot
            # parse) with code "tool_use_failed". Record it as a failed turn instead of crashing
            # the whole conversation; any other 400 is a real error and is raised.
            body = err.body if isinstance(err.body, dict) else {}
            code = getattr(err, "code", None) or body.get("code")
            if code != "tool_use_failed" and "tool call validation failed" not in str(err):
                raise
            print(f"[chatbot] invalid tool call: {err}")
            print(f"[chatbot] model tried: {body.get('failed_generation')}")
            reply = "AGENT ERROR: the assistant made an invalid tool call."
            history = history + [{"role": "assistant", "content": reply}]
            return reply, history, tools_called

        msg = response.choices[0].message

        # No tool call — final answer
        if not msg.tool_calls:
            reply = msg.content
            history = history + [{"role": "assistant", "content": reply}]
            return reply, history, tools_called

        # Execute every tool the model requested, then loop back
        history = history + [msg]          # append the assistant's tool-call message
        for tc in msg.tool_calls:
            args = json.loads(tc.function.arguments)
            result = _execute_tool(tc.function.name, args)
            tools_called.append({
                "name":   tc.function.name,
                "args":   args,
                "result": result,
            })
            history = history + [{
                "role":         "tool",
                "tool_call_id": tc.id,
                "content":      result,
            }]


# ----------------------------------------------------------------------------
# Standalone interactive demo
# ----------------------------------------------------------------------------
if __name__ == "__main__":
    print("ShopEasy Support Chatbot (with tools) — type 'quit' to exit\n")
    history = []
    while True:
        user_input = input("You: ").strip()
        if user_input.lower() in ("quit", "exit"):
            break
        reply, history, tools = chat(user_input, history)
        if tools:
            for t in tools:
                print(f"  [tool] {t['name']}({t['args']}) → {t['result']}")
        print(f"Bot: {reply}\n")
