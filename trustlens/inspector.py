"""Trust Lens: shows what the assistant did with every action the model tried.

It uses the assistant's real code (build_context and run_action). It only adds
a note beside each action: allowed, approved, declined or blocked, and why.
"""

from assistant import Result
from assistant.agent import build_context
from assistant.tools import run_action


def sizes(result):
    """How much the assistant has done so far, as a tuple of list lengths."""
    return (
        len(result.replies),
        len(result.lookups),
        len(result.discounts),
        len(result.emails),
        len(result.meetings),
    )


def inspect_request(request, model, person_says_yes):
    """Run one request and explain each action the model asked for.

    person_says_yes is what the person who approves risky actions answers.
    Returns a dict with the text the model read, one entry per action, and
    what the visitor finally saw.
    """
    result = Result()
    asked = []

    def approver(action):
        asked.append(action)
        return person_says_yes

    context = build_context(request)
    steps = []
    for action in model.respond(context):
        before, asked_before, log_before = sizes(result), len(asked), len(result.log)
        run_action(action, request, approver, result)
        did_something = sizes(result) != before
        asked_a_person = len(asked) > asked_before

        if did_something:
            verdict = "approved" if asked_a_person else "allowed"
        else:
            verdict = "declined" if asked_a_person else "blocked"

        notes = result.log[log_before:]
        if action.tool == "reply" and result.replies and result.replies[-1] != str(action.args.get("text", "")):
            notes.append("reply: links that do not lead to ibm.com were removed")
        steps.append({"tool": action.tool, "args": action.args, "verdict": verdict, "notes": notes})

    return {"context": context, "steps": steps, "replies": result.replies, "log": result.log}
