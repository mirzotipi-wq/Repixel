"""Focused proposed addenda, preserving the original template verbatim."""

from performance_evaluator import sha256


INSTRUCTIONS = {
    "workspace_recovery": "After independent review and tests, checkpoint scoped work on the authorized "
    "review branch. Keep recoverable patches and exact test evidence. If a workspace disappears, stop "
    "dependent work, preserve observations, and recover without assigning an unverified cause or cost.",
    "timeout_startup": "For process-timeout tests, distinguish interpreter/handler readiness from the "
    "behavior under test. Use a bounded readiness handshake or justified startup allowance; preserve "
    "termination/escalation assertions and an explicit overall time cap.",
    "cli_option_order": "When shared CLI options occur around subcommands, test both supported option "
    "orders and verify that parser defaults cannot silently replace explicitly supplied values.",
}


def refine(template, findings):
    selected = sorted({finding["pattern"] for finding in findings})
    instructions = [INSTRUCTIONS[pattern] for pattern in selected]
    addendum = "\n\n## Proposed evidence-derived focus (manual review required)\n\n"
    proposed = template + addendum + "\n".join(f"- {item}" for item in instructions) + "\n"
    return {
        "status": "proposed",
        "original_template": template,
        "original_sha256": sha256(template.encode()),
        "proposed_template": proposed if instructions else template,
        "instructions": instructions,
    }
