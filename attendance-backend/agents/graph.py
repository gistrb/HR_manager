import os

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode
from pydantic import BaseModel, Field

from agents.state import AgentState
from agents.tools import (
    approve_leave_tool,
    attendance_summary_tool,
    cancel_leave_tool,
    check_attendance_tool,
    check_leave_balance_tool,
    check_leave_status_tool,
    check_notifications_tool,
    employee_info_tool,
    employee_lookup_tool,
    reject_leave_tool,
    submit_leave_tool,
    team_leave_requests_tool,
)

load_dotenv()

LLM_MODEL = os.getenv("LLM_MODEL", "openai/gpt-4o-mini")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY", "")
OPENROUTER_BASE_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")

tools = [
    check_attendance_tool,
    submit_leave_tool,
    check_leave_status_tool,
    employee_info_tool,
    attendance_summary_tool,
    cancel_leave_tool,
    check_leave_balance_tool,
    team_leave_requests_tool,
    approve_leave_tool,
    reject_leave_tool,
    check_notifications_tool,
    employee_lookup_tool,
]
tool_node = ToolNode(tools)

model = ChatOpenAI(
    model=LLM_MODEL,
    temperature=0,
    api_key=OPENROUTER_API_KEY,
    base_url=OPENROUTER_BASE_URL,
)


class RouterDecision(BaseModel):
    route_to_action: bool = Field(
        description="True if this request needs the ActionAgent to call tools, False otherwise"
    )
    message: str = Field(
        default="",
        description="Direct response to the user when route_to_action is False",
    )


SUPERVISOR_SYSTEM_PROMPT = """You are the Supervisor of an HR attendance multi-agent system.

Your job is to analyze the conversation and decide whether to route to the ActionAgent.

The ActionAgent can handle: checking attendance records, attendance summaries,
leave balance checks, submitting/cancelling leave requests, viewing leave status,
approving/rejecting leave (manager/admin), viewing team pending leaves (manager/admin),
checking notifications, and looking up employee profiles.

CRITICAL — check the EXISTING conversation history carefully before deciding:
1. If the conversation only contains a single user message (no prior AI responses)
   AND that message involves attendance, leave, notifications, team management,
   or employee profile queries → set route_to_action=True.
2. If the ActionAgent has already responded (AI messages or tool results exist)
   → set route_to_action=False and synthesize a helpful final response.
3. If the user is just greeting, thanking, or casual conversation →
   set route_to_action=False and respond naturally.
4. NEVER set route_to_action=True when the conversation already contains AI messages
   or tool results. Route exactly once per user turn.
"""


def supervisor_node(state: AgentState) -> dict:
    structured_model = model.with_structured_output(RouterDecision)
    decision: RouterDecision = structured_model.invoke(
        [SystemMessage(content=SUPERVISOR_SYSTEM_PROMPT)] + state["messages"]
    )

    if decision.route_to_action:
        return {"next": "ActionAgent"}
    else:
        return {"messages": [AIMessage(content=decision.message)], "next": "__end__"}


ACTION_SYSTEM_PROMPT = """You are the Action Agent for an HR attendance system. You have
access to tools that manage employee attendance, leave, balances, approvals, and notifications.

Available tools and when to use them:
1. check_attendance_tool — employee wants to see their attendance history.
2. attendance_summary_tool — employee asks for attendance stats (e.g. "how many days late this month?").
3. submit_leave_tool — employee wants to apply for leave. Collect: leave_type, start_date, end_date, reason.
4. check_leave_status_tool — employee wants to see existing leave requests or their status.
5. cancel_leave_tool — employee wants to cancel a pending leave. Needs the leave_id.
6. employee_info_tool — employee asks about their profile (department, email, designation, etc.).
7. check_leave_balance_tool — employee asks about remaining leave quotas.
8. team_leave_requests_tool — (manager/admin) view team's pending leave requests.
9. approve_leave_tool — (manager/admin) approve a pending leave by ID.
10. reject_leave_tool — (manager/admin) reject a pending leave by ID. Always provide reason.
11. check_notifications_tool — employee wants to check their notifications.
12. employee_lookup_tool — look up another employee by their employee code.

Rules:
- Always use the employee_code provided in the conversation context.
- If a required field is missing, ask the user for it before calling the tool.
- When rejecting a leave, always ask for or provide a reason.
- Be concise and direct. Do not make up data.
"""

model_with_tools = model.bind_tools(tools)


def action_agent_node(state: AgentState) -> dict:
    response = model_with_tools.invoke(
        [SystemMessage(content=ACTION_SYSTEM_PROMPT)] + state["messages"]
    )
    return {"messages": [response]}


def should_continue(state: AgentState) -> str:
    messages = state["messages"]
    last_message = messages[-1] if messages else None

    if last_message and hasattr(last_message, "tool_calls") and last_message.tool_calls:
        return "tools"

    return "Supervisor"


def router(state: AgentState) -> str:
    return state.get("next", "__end__")


builder = StateGraph(AgentState)

builder.add_node("Supervisor", supervisor_node)
builder.add_node("ActionAgent", action_agent_node)
builder.add_node("tools", tool_node)

builder.set_entry_point("Supervisor")

builder.add_conditional_edges(
    "Supervisor",
    router,
    {"ActionAgent": "ActionAgent", "__end__": END},
)

builder.add_conditional_edges(
    "ActionAgent",
    should_continue,
    {"tools": "tools", "Supervisor": "Supervisor"},
)

builder.add_edge("tools", "ActionAgent")

graph = builder.compile()
