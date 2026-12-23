# Raghunex Sentinel

Evidence-linked weekly engineering reports and priority review queues. Built for OpenClaw Challenge: Round 2 — Workshop Wonders.

## Quick start (Python 3.10+, no pip dependencies)

```bash
python3 -m unittest discover -s tests -v
python3 sentinel.py
```

Open `output/dashboard.html` in your browser and inspect `output/report.json`. The offline baseline is deterministic, **not AI**. All six records are fictional; it does not access a real repository or account.

## OpenClaw integration

Install OpenClaw and configure a model provider following https://docs.openclaw.ai/start/getting-started. Use an isolated OpenClaw instance for this demo. Do not grant access to personal files, accounts, external tools, or production data. Configure your provider using its supported authentication method (never commit secrets).

Create the agent from the project directory:
```bash
openclaw agents add sentinel --workspace "$PWD" --non-interactive
openclaw skills list --agent sentinel
python3 sentinel.py --mode openclaw --agent sentinel
```

The workspace skill is in `skills/sentinel-weekly/SKILL.md`. The adapter also includes the skill instructions and mock data in a fresh agent session via the documented CLI. The response must pass schema checks; error/timeout stops the run rather than silently replacing it with simulated AI. The server/CLI must be running and have a configured model. Workflows use no external write actions; the output is a local *draft*.

## Architecture

Mock project records → OpenClaw agent (or explicitly selected offline baseline) → strict record validation → deterministic severity ordering → JSON report and static mobile-friendly dashboard.

Source states, evidence and counts always come from the fixture. Model-suggested next steps are unverified drafts, not facts. No tickets are automatically closed or sent. Treat the input as untrusted data, and review model-generated prose for unsupported claims. The validator enforces IDs and states, not semantic truth of every suggestion.

## Optional NVIDIA OpenShell lab (not yet validated)

Use a disposable OpenClaw instance and a separately installed, configured OpenShell gateway. See https://docs.openclaw.ai/gateway/openshell. Install the official plugin with:
```bash
openclaw plugins install @openclaw/openshell-sandbox
```
Carefully merge `config/openshell.example.json` into the lab's config after backing it up (never replace credentials). Review the effective allowlist and confirm elevated tools are disabled. Install an explicit policy on the OpenShell gateway restricting filesystem and outbound access to the intended lab. The example selects the backend but does **not** implement or attest a complete OpenShell policy. Follow the current official docs to configure a policy suitable for your version.
```bash
openclaw config validate
openclaw gateway restart
openclaw sandbox explain --agent sentinel
openclaw plugins inspect openshell --runtime --json
```

To demonstrate actual sandbox work, use a second disposable session with a workspace containing only the synthetic fixture and ask the agent to read data/project.json and write a short summary into a new file in that workspace. Verify the resulting file and sandbox list. Configure a distinct, intentionally denied directory that contains only a dummy marker; ask the sandbox to write a harmless test marker there and inspect the actual denial. If the sandbox or policy cannot be verified, do not claim security award eligibility. No real credentials or host files are needed. Do not expose the gateway publicly.

```bash
openclaw sandbox list
openshell sandbox list
```

This optional environment has not been run here. The main CLI route deliberately performs inference only, so a successful report alone does not attest OpenShell enforcement.

## Reproducibility

Fixture: 6 items, 2 completed, 3 open, 1 planned. DEV-102 is critical and first in the review queue. Tests check prioritization, IDs, state preservation, duplicate/missing records, response parsing, and HTML escaping. Live model performance, latency, and OpenShell denial evidence are not measured.

Third-party dependencies: OpenClaw, optional NVIDIA OpenShell, and a supported model provider (fees may apply). The baseline only requires the Python standard library. No model provider was used in the offline test. Source and article were AI-assisted. No live GitHub or Gmail integration is implemented.

Developer: Shivam Patil · Raghunex AI.
