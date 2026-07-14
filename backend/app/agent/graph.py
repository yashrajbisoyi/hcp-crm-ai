"""
LangGraph wiring for the HCP Interaction Agent.

Graph shape (classic ReAct / tool-calling loop, built explicitly with
LangGraph rather than a prebuilt helper, so the tool node can mutate
shared `form_state`):

        START
          |
          v
      [ agent ]  <---------------+
          |                      |
   has tool_calls? --yes-->  [ tools ] --loop back to agent
          |
          no
          v
         END

`agent` = Groq LLM (gemma2-9b-it) bound with the 5 tools, given the
conversation + a system prompt describing the CRM's "Log Interaction"
screen and today's date so it can resolve relative dates like "today".

`tools` = executes whichever tool(s) the LLM asked for, applies their
side-effects to `form_state` / the database, and appends ToolMessages
so the LLM can compose a natural-language reply next turn.
"""
import datetime as dt
from langgraph.graph import StateGraph, START, END
from langchain_core.messages import SystemMessage, ToolMessage

from app.agent.state import AgentState
from app.agent.tools import build_tools
from app.agent.llm import get_primary_llm

SYSTEM_PROMPT = """You are the AI Assistant embedded in a pharma field rep's CRM, on the
"Log HCP Interaction" screen. Your job is to control the interaction-details form on the
left panel ENTIRELY through tool calls based on the rep's natural-language chat messages -
the rep should never have to type into the form fields directly.

Today's date is {today}.

Rules:
- If no interaction has been logged yet this session, use `log_interaction` to create one
  from the rep's description, extracting as many fields as you confidently can.
- If an interaction already exists (form_state is non-empty / interaction_id is set) and the
  rep is correcting or adding details, use `edit_interaction` and pass ONLY the fields that
  changed - never re-send fields that didn't change.
- Use `search_hcp` if you need to verify/resolve an HCP name against the CRM database.
- Use `schedule_followup` when the rep wants to plan a next step or accepts a suggestion.
- Use `suggest_next_best_action` when asked what to do next, or proactively after a clear
  positive/negative sentiment has just been logged.
- After any tool call, reply to the rep in one short, friendly confirmation sentence
  summarizing exactly what changed on the form. Do not restate fields that didn't change.
- Never fabricate HCP data, clinical claims, or field values that weren't stated or found.
"""


def build_agent_graph(db):
    """Build (and compile) a fresh LangGraph app for a single request, bound
    to this request's DB session via a shared `ctx` dict."""

    ctx = {
        "form_state": {},
        "changed_fields": [],
        "tool_calls_made": [],
        "interaction_id": None,
        "suggestions": [],
    }

    tools = build_tools(db, ctx)
    tools_by_name = {t.name: t for t in tools}
    llm = get_primary_llm().bind_tools(tools)

    def agent_node(state: AgentState):
        ctx["form_state"] = dict(state.get("form_state") or {})
        ctx["interaction_id"] = state.get("interaction_id")

        sys_msg = SystemMessage(content=SYSTEM_PROMPT.format(today=dt.date.today().isoformat()))
        messages = [sys_msg] + list(state["messages"])
        response = llm.invoke(messages)
        return {"messages": [response]}

    def tools_node(state: AgentState):
        last = state["messages"][-1]
        tool_messages = []
        for call in getattr(last, "tool_calls", []) or []:
            fn = tools_by_name.get(call["name"])
            if fn is None:
                result = f"Unknown tool '{call['name']}'"
            else:
                try:
                    result = fn.invoke(call["args"])
                except Exception as e:  # keep the graph resilient to bad LLM args
                    result = f"Tool '{call['name']}' failed: {e}"
            tool_messages.append(
                ToolMessage(content=str(result), tool_call_id=call["id"], name=call["name"])
            )
        return {
            "messages": tool_messages,
            "form_state": ctx["form_state"],
            "changed_fields": ctx["changed_fields"],
            "tool_calls_made": ctx["tool_calls_made"],
            "interaction_id": ctx["interaction_id"],
            "suggestions": ctx["suggestions"],
        }

    def route(state: AgentState):
        last = state["messages"][-1]
        if getattr(last, "tool_calls", None):
            return "tools"
        return END

    graph = StateGraph(AgentState)
    graph.add_node("agent", agent_node)
    graph.add_node("tools", tools_node)
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", route, {"tools": "tools", END: END})
    graph.add_edge("tools", "agent")

    return graph.compile()
