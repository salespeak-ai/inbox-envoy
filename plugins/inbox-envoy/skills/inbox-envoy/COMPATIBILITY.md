# Compatibility status

Inbox Envoy is designed for personal agents capable of consuming an Agent Skills-style instruction bundle, or a faithful translation into a custom bot/template. Whether a named agent can install a ZIP, read email, create labels, run unattended schedules, retain state, and restrict outbound interactions is host-specific.

| Surface | Skill delivery | Live mailbox integration | Unattended tasks | Live company-agent questioner | Status |
| --- | --- | --- | --- | --- | --- |
| Claude environments | Native skill/import where supported | Host-dependent | Host-dependent | Disabled without enforced isolation | Claude Code 2.1.202: clean install of v0.1.0-beta.3 and a practice-inbox run passed Nov 17, 2026. Not a live-mailbox test. Other Claude environments not verified. |
| ChatGPT | Host-specific installation | Host-dependent | Host-dependent | Disabled without enforced isolation | Not verified by this release |
| Grok bot or template | Template adaptation | Host-dependent | Host-dependent | Disabled without enforced isolation | v0.1.0-beta.4 skill files loaded in a Grok Bot agent session passed the 9-email practice inbox (preview mode, both injections flagged), Nov 20, 2026. Template import, live mailbox, labels and schedules not tested; triage isolation is instruction-only. |
| Other personal agents | Host-specific installation | Host-dependent | Host-dependent | Disabled without enforced isolation | Not verified by this release |

Do not interpret this table as asserting a platform feature. A platform passes when a fresh agent completes the tests in `tests/ACCEPTANCE.md` in the GitHub repository: discover permissions, preview sample, create schedule *with permission*, verify next run, reconcile correction, safely downgrade, and report outbound status accurately.

**Tested so far:** a clean install of v0.1.0-beta.3 into Claude Code 2.1.202, by `skill.zip` and by `npx skills add`, followed by a read-only run on the practice inbox in the repository's `examples/test-inbox/`, passed on Nov 17, 2026. This is not a live-mailbox test and not a full `tests/ACCEPTANCE.md` pass.


<!-- BEGIN D1-D2A 2026-11-06 -->
## Personal-agent portability and capabilities

Inbox Envoy is designed to work with **all personal agents able to load skill instructions (or equivalent custom instructions) and use an authorized mailbox connection**. This statement describes the skill's portability, not certification that every agent can autonomously read, schedule, label, or send mail.

- **Observe:** Requires authorized read access. It must not modify mail or contact senders.
- **Label/archive:** Requires explicit user permission and actual host mail tools; archive only approved calibrated safe categories and keep recovery possible.
- **Scheduled triage:** Requires a host scheduler that can be created, inspected and revoked by the user.
- **Draft-only evidence screening:** Requires separate screening opt-in and draft ability. The full first message is previewed for approval.
- **Autonomous screening:** Requires separately verified host-enforced isolation, output controls, auditable send permissions, rate and thread caps, a working kill switch, and revocation. Otherwise draft-only.

Use the host's skill import workflow or equivalent instruction installation. Run [`tests/ACCEPTANCE.md`](https://github.com/salespeak-ai/inbox-envoy/blob/main/tests/ACCEPTANCE.md) for the host's actual capabilities. Tests of individual sending or protocol features should be stated as tested/unverified separately from general instruction portability.
<!-- END D1-D2A 2026-11-06 -->
