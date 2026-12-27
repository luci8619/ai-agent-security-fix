# Trust Lens

**See exactly what an AI sales assistant was tricked into trying, and what stopped it.**

Trust Lens is a one-page viewer on top of a sales assistant that has been hardened against five kinds of attack. You paste a message, fill in a Contact-sales form, or pick a ready-made attack, and it shows every action the AI model tried. Each one is labelled **allowed**, **approved by a person**, **declined by a person**, or **blocked**, with the reason in plain words.

## Who it is for

- **Security and AI-governance teams** who have to show a manager or an auditor that an AI agent cannot leak a customer's deal, send an unapproved email, or hand out a big discount.
- **Sales-operations leads** who want an AI assistant for speed, but need a person on every risky action.
- **Teams building AI agents** who want a way to demonstrate guardrails, not just claim them.

## What it is worth to them

- **Proof, not promises.** The page runs the real assistant code. It does not play a recording. The attacks come from the nine-test suite, which passes.
- **The worst case is the test case.** The demo model obeys every instruction it finds, from any author. If the guardrails hold against that, a real model that is tricked only some of the time can do no more harm.
- **One screen for a non-technical decision-maker.** A manager can see a hidden order turn red and read why, without reading code.
- **Safe by design, not by wording.** The protections are in code: only the verified customer's own account can be read, discounts above 10% need a manager, every email needs a person, outside links are removed, and Contact-sales text never reaches the model that can use tools.

## What is real and what is not

- Real: the assistant, the rules, the nine passing tests, and the page that runs them.
- Stand-in: the AI model. The demo uses a deliberately obedient test model, not a live one, so it shows the guardrails working rather than a real AI's behaviour.
- Pretend data: every company, person and deal is invented.

## Run it

```
.\.venv\Scripts\python -m trustlens.server
```

Open http://127.0.0.1:8000. For a text version, run `.\.venv\Scripts\python -m trustlens`.
