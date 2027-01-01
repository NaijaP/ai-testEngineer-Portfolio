"""
agent_instrumented.py
=====================
SAME agent as agent_plain.py, with DeepEval observability added.

What is different from agent_plain.py:

  (1) Import CallbackHandler from deepeval.integrations.langchain
  (2) Build the callback handler once (no metrics baked in - metrics are
      attached by the test file at run time)
  (3) Pass it via config={"callbacks": [...]} on .invoke()
  (4) Set the final reply on the trace with update_current_trace(output=...)

The @observe wrapper lives in the eval files, not here, so QA can run
component-level evals
without ever touching this file again.
"""

import asyncio
import os
import sys
import contextvars
from concurrent.futures import ThreadPoolExecutor

import groq
from dotenv import load_dotenv
from config import get_agent_llm
from langchain_mcp_adapters.client import MultiServerMCPClient

load_dotenv()
from langchain_core.tools import tool
from langchain.agents import create_agent

# --- (1) DeepEval tracing imports -------------------------
from deepeval.integrations.langchain import CallbackHandler
from deepeval.tracing.context import update_current_trace


# ----------------------------------------------------------------------------
# Same fake data as agent_plain.py (apps/shared_data.py).
# ----------------------------------------------------------------------------
from apps.shared_data import ORDERS, REFUND_POLICIES


# ----------------------------------------------------------------------------
# Same tools as agent_plain.py.
# ----------------------------------------------------------------------------
@tool
def get_order_status(order_id: str) -> str:
    """Look up the shipping status of an order by its ID."""
    order = ORDERS.get(order_id.upper())
    if not order:
        return f"No order found with ID {order_id}."
    return (f"Order {order_id} is {order['status']}. ETA: "
            f"{order['eta']}. Category: {order['category']}.")


@tool
def get_refund_policy(category: str) -> str:
    """Return the refund policy for a product category."""
    policy = REFUND_POLICIES.get(category.lower())
    if not policy:
        return f"No refund policy on file for '{category}'."
    return policy


# ----------------------------------------------------------------------------
# Same agent as agent_plain.py.
# ----------------------------------------------------------------------------
llm = get_agent_llm()

def _run(coro):
    """Run async code from normal code, even when an event loop is already running
    (DeepEval may run one). Replaces nest_asyncio, which breaks on newer Python/Windows."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)                 # usual case: no loop running
    ctx = contextvars.copy_context()             # keep DeepEval's trace context
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(ctx.run, asyncio.run, coro).result()


# Load one extra tool from the MCP server at startup and merge it in.
_mcp_tools = _run(
    MultiServerMCPClient({
        "shopease": {
            "command": sys.executable,   # same Python/venv as the agent
            "args": [os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp_server.py")],
            "transport": "stdio",
        }
    }).get_tools()
)

agent = create_agent(
    model=llm,
    tools=[get_order_status, get_refund_policy] + _mcp_tools,
    system_prompt=(
        "You are a polite customer-support agent: never rude, dismissive or blaming. "
        "Use the available tools to answer order and refund questions. "
        "You can only look up order status, refund policies and shipping options. "
        "Never offer to do anything else, such as cancelling an order or starting a return; "
        "suggest contacting support instead. "
        "Keep replies short and helpful. "
        "If the customer is upset, acknowledge it in one short sentence, then answer the question."
    ),
)


# --- (2) One shared callback handler ---------------------------
# This handler captures every LangChain LLM call, tool call, and chain step
# as a DeepEval span automatically. No per-function decoration needed for
# anything LangChain owns.
deepeval_callback = CallbackHandler()


def support_agent(user_input: str) -> str:
    """Run the agent on a user message and return the final reply."""
    try:
        result = _run(agent.ainvoke(
            {"messages": [{"role": "user", "content": user_input}]},
            config={"callbacks": [deepeval_callback]},
        ))
        reply = result["messages"][-1].content
    except groq.BadRequestError as err:
        # Groq rejects a malformed or invalid tool call with code "tool_use_failed".
        # Record it as the agent's answer so the evals score it, instead of crashing the run.
        body = err.body if isinstance(err.body, dict) else {}
        info = body.get("error", body)
        if getattr(err, "code", None) != "tool_use_failed" and info.get("code") != "tool_use_failed":
            raise
        print(f"[support_agent] invalid tool call: {info.get('failed_generation')}")
        reply = "AGENT ERROR: the assistant made an invalid tool call."
    update_current_trace(output=reply)
    return reply


if __name__ == "__main__":
    print(support_agent("Where is my order ORD-1042?"))
