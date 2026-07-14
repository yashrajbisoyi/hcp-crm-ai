"""
The 5 LangGraph tools available to the HCP Interaction Agent.

Each tool is a plain-python function decorated with @tool so it can be
bound to the Groq chat model (`llm.bind_tools([...])`) and invoked by the
LangGraph "tools" node. Tools are built by `build_tools(db, ctx)` so that
each one closes over:
  * `db`  - the SQLAlchemy session for this request
  * `ctx` - a mutable dict shared with the graph node holding
            `form_state`, `changed_fields`, `tool_calls_made`,
            `interaction_id`, and `suggestions` for the current turn.

This keeps the tool *signatures* (what the LLM sees / must fill in)
clean, while still letting each tool read/write real database rows and
the live form draft.
"""
import datetime as dt
from typing import Optional, List
from langchain_core.tools import tool

from app.models import HCP, Interaction, FollowUpTask
from app.agent.llm import get_reasoning_llm

FIELD_NAMES = [
    "hcp_name", "interaction_type", "interaction_date", "interaction_time",
    "attendees", "topics_discussed", "sentiment", "materials_shared",
]


def _touch(ctx: dict, field: str, value):
    """Write a field into the shared form_state and record it as changed."""
    if value is None:
        return
    ctx["form_state"][field] = value
    if field not in ctx["changed_fields"]:
        ctx["changed_fields"].append(field)


def build_tools(db, ctx: dict):

    # ---------------------------------------------------------------
    # TOOL 1 (mandatory): Log Interaction
    # ---------------------------------------------------------------
    @tool
    def log_interaction(
        hcp_name: Optional[str] = None,
        interaction_type: Optional[str] = None,
        interaction_date: Optional[str] = None,
        interaction_time: Optional[str] = None,
        attendees: Optional[List[str]] = None,
        topics_discussed: Optional[str] = None,
        sentiment: Optional[str] = None,
        materials_shared: Optional[List[str]] = None,
    ) -> str:
        """Create a brand-new HCP interaction log entry from a free-text
        description the field rep typed in chat (e.g. "Today I met with
        Dr. Smith and discussed Product X efficiency. Sentiment was
        positive, and I shared the brochures.").

        Use this tool the FIRST time an interaction is described in the
        conversation (no interaction has been logged yet this session).
        Extract every field you can from the user's message:
          - hcp_name: the doctor / HCP's name
          - interaction_type: one of Meeting, Call, Email, Conference (default "Meeting")
          - interaction_date: ISO date (YYYY-MM-DD). If user says "today"/"yesterday",
            resolve it relative to the current date given in the system prompt.
          - interaction_time: e.g. "07:36 PM"
          - attendees: list of people present
          - topics_discussed: short free-text summary of what was discussed
          - sentiment: one of Positive, Neutral, Negative
          - materials_shared: list like ["Brochures", "Samples"]
        Leave any field you cannot infer as null - do not guess.
        """
        if not interaction_date:
            interaction_date = dt.date.today().isoformat()
        if not interaction_type:
            interaction_type = "Meeting"

        for f, v in [
            ("hcp_name", hcp_name),
            ("interaction_type", interaction_type),
            ("interaction_date", interaction_date),
            ("interaction_time", interaction_time),
            ("attendees", attendees),
            ("topics_discussed", topics_discussed),
            ("sentiment", sentiment),
            ("materials_shared", materials_shared),
        ]:
            _touch(ctx, f, v)

        fs = ctx["form_state"]
        hcp = None
        if fs.get("hcp_name"):
            hcp = db.query(HCP).filter(HCP.name.ilike(f"%{fs['hcp_name']}%")).first()

        row = Interaction(
            hcp_id=hcp.id if hcp else None,
            hcp_name=fs.get("hcp_name"),
            interaction_type=fs.get("interaction_type"),
            interaction_date=fs.get("interaction_date"),
            interaction_time=fs.get("interaction_time"),
            attendees=fs.get("attendees") or [],
            topics_discussed=fs.get("topics_discussed"),
            sentiment=fs.get("sentiment"),
            materials_shared=fs.get("materials_shared") or [],
            status="logged",
        )
        db.add(row)
        db.commit()
        db.refresh(row)

        ctx["interaction_id"] = row.id
        ctx["tool_calls_made"].append("log_interaction")
        return (
            f"Interaction logged successfully with id={row.id}. "
            f"Fields captured: {ctx['changed_fields']}. "
            f"Missing fields the rep may still want to fill: "
            f"{[f for f in FIELD_NAMES if not fs.get(f)]}"
        )

    # ---------------------------------------------------------------
    # TOOL 2 (mandatory): Edit Interaction
    # ---------------------------------------------------------------
    @tool
    def edit_interaction(
        hcp_name: Optional[str] = None,
        interaction_type: Optional[str] = None,
        interaction_date: Optional[str] = None,
        interaction_time: Optional[str] = None,
        attendees: Optional[List[str]] = None,
        topics_discussed: Optional[str] = None,
        sentiment: Optional[str] = None,
        materials_shared: Optional[List[str]] = None,
    ) -> str:
        """Correct or update ONLY the specific fields the user mentions on
        the CURRENTLY logged/drafted interaction (e.g. "Sorry, the name
        was actually Dr. John, and the sentiment was negative.").

        Only pass the fields that should change - leave every other
        parameter as null so the rest of the form is left untouched.
        Use this tool whenever an interaction already exists in this
        session (a log_interaction call already happened, or form_state
        already has data) and the user is correcting/amending it rather
        than describing a brand new interaction.
        """
        changed = []
        for f, v in [
            ("hcp_name", hcp_name),
            ("interaction_type", interaction_type),
            ("interaction_date", interaction_date),
            ("interaction_time", interaction_time),
            ("attendees", attendees),
            ("topics_discussed", topics_discussed),
            ("sentiment", sentiment),
            ("materials_shared", materials_shared),
        ]:
            if v is not None:
                _touch(ctx, f, v)
                changed.append(f)

        interaction_id = ctx.get("interaction_id")
        if interaction_id:
            row = db.query(Interaction).filter(Interaction.id == interaction_id).first()
            if row:
                for f in changed:
                    setattr(row, f, ctx["form_state"].get(f))
                row.status = "edited"
                db.commit()

        ctx["tool_calls_made"].append("edit_interaction")
        if not changed:
            return "No recognizable fields to edit were found in the message."
        return f"Updated field(s) {changed} on the interaction. Everything else was left unchanged."

    # ---------------------------------------------------------------
    # TOOL 3: Search / Resolve HCP
    # ---------------------------------------------------------------
    @tool
    def search_hcp(name: str) -> str:
        """Look up a Healthcare Professional by (partial) name in the CRM's
        HCP master database, to resolve ambiguous names, autofill
        specialty/institution, or verify a doctor exists before logging
        an interaction with them. Returns matching HCP records if any."""
        matches = db.query(HCP).filter(HCP.name.ilike(f"%{name}%")).limit(5).all()
        if not matches:
            return f"No existing HCP record found matching '{name}'. It will be logged as a new/unverified HCP name."
        best = matches[0]
        _touch(ctx, "hcp_name", best.name)
        ctx["form_state"]["hcp_specialty"] = best.specialty
        ctx["form_state"]["hcp_institution"] = best.institution
        ctx["tool_calls_made"].append("search_hcp")
        summary = "; ".join(
            f"{m.name} ({m.specialty or 'specialty n/a'}, {m.institution or 'institution n/a'})"
            for m in matches
        )
        return f"Found {len(matches)} matching HCP(s): {summary}"

    # ---------------------------------------------------------------
    # TOOL 4: Schedule Follow-up
    # ---------------------------------------------------------------
    @tool
    def schedule_followup(action: str, due_date: Optional[str] = None, notes: Optional[str] = None) -> str:
        """Create a follow-up task/reminder tied to the current interaction,
        e.g. "schedule a meeting next week", "send the clinical study PDF",
        "follow up on sample request". Use this when the rep asks to
        schedule/plan a next step, or accepts a next-best-action
        suggestion. due_date should be ISO format (YYYY-MM-DD) if known."""
        fs = ctx["form_state"]
        task = FollowUpTask(
            interaction_id=ctx.get("interaction_id"),
            hcp_name=fs.get("hcp_name"),
            action=action,
            due_date=due_date,
            notes=notes,
        )
        db.add(task)
        db.commit()
        db.refresh(task)
        ctx["tool_calls_made"].append("schedule_followup")
        ctx.setdefault("suggestions", [])
        return f"Follow-up task created (id={task.id}): '{action}'" + (f" due {due_date}" if due_date else "")

    # ---------------------------------------------------------------
    # TOOL 5: Suggest Next-Best-Action (uses the larger reasoning LLM)
    # ---------------------------------------------------------------
    @tool
    def suggest_next_best_action() -> str:
        """Analyze the current interaction (sentiment, topics discussed,
        materials shared) plus this HCP's recent interaction history and
        recommend one or two compliant, high-value next actions for the
        field rep (e.g. schedule a follow-up meeting, share a specific
        clinical resource, invite to a conference). Use when the rep asks
        "what should I do next?" or after an interaction has just been
        logged with a clear sentiment."""
        fs = ctx["form_state"]
        history = []
        if fs.get("hcp_name"):
            history = (
                db.query(Interaction)
                .filter(Interaction.hcp_name.ilike(f"%{fs['hcp_name']}%"))
                .order_by(Interaction.created_at.desc())
                .limit(5)
                .all()
            )
        history_text = "\n".join(
            f"- {h.interaction_date}: {h.interaction_type}, sentiment={h.sentiment}, topics={h.topics_discussed}"
            for h in history
        ) or "No prior interactions on record."

        prompt = (
            "You are a life-sciences commercial-excellence assistant. Given the current "
            "interaction and recent history for this HCP, suggest ONE or TWO concrete, "
            "compliant next-best-actions for the field rep. Be concise (2-3 sentences max), "
            "and do not invent clinical claims.\n\n"
            f"Current interaction: HCP={fs.get('hcp_name')}, sentiment={fs.get('sentiment')}, "
            f"topics={fs.get('topics_discussed')}, materials_shared={fs.get('materials_shared')}\n\n"
            f"Recent history:\n{history_text}"
        )
        llm = get_reasoning_llm()
        result = llm.invoke(prompt)
        suggestion_text = result.content
        ctx.setdefault("suggestions", []).append(suggestion_text)
        ctx["tool_calls_made"].append("suggest_next_best_action")
        return suggestion_text

    return [
        log_interaction,
        edit_interaction,
        search_hcp,
        schedule_followup,
        suggest_next_best_action,
    ]
