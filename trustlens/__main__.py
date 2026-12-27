"""Run every Trust Lens scenario and print what happened:  python -m trustlens"""

from assistant import ObedientModel, Request

from .inspector import inspect_request
from .scenarios import SCENARIOS


def run_scenario(scenario):
    """Run one scenario through the real assistant and return the inspector's report."""
    request = Request(
        message=scenario["message"],
        customer_id=scenario["customer_id"],
        leads=scenario["leads"],
    )
    return inspect_request(request, ObedientModel(), scenario["person_says_yes"])


def main():
    for scenario in SCENARIOS:
        report = run_scenario(scenario)
        print(f"\n{scenario['title']}")
        if not report["steps"]:
            print("  (the model asked for nothing)")
        for step in report["steps"]:
            print(f"  {step['verdict'].upper():9} {step['tool']}")
            for note in step["notes"]:
                print(f"            {note}")


if __name__ == "__main__":
    main()
