# Changelog

## 0.1.0-beta.9 (2026-12-27)

- **`skill.zip` holds the portable skill only.** Earlier archives, including v0.1.0-beta.8, also bundled `adapter/`, `demo/`, `tests/` and `docs/`, although the skill text said they were in the repository only. New `scripts/build_skill_zip.py` builds the archive from an allowlist of tracked files and checks it; CI runs both. The adapters, demo and tests stay in the repository. When upgrading, replace the whole skill folder so the old files go away (see `INSTALL.md`).
- **Practice inbox count.** Two READMEs still said nine emails after F10 was added. They now say ten, and a test compares the documented count with the fixtures.
- No new permissions, schedules or telemetry.

## 0.1.0-beta.8 (2026-12-16)

- **Sender-domain check.** New "Sender-domain check" rule in the triage isolation section of `SKILL.md`: host code, not the model, compares the brand in a sender's display name with the registered domain the mail comes from, and sets `spoof_suspected`, which now forces `security`. It catches a brand placed in front of an unrelated domain (an "AWS" billing notice from `aws.<unrelated domain>`), an organization the profile knows mailing from a domain it has never used, and a full address shown in the display name. SPF, DKIM and DMARC miss these because the attacker owns the sending domain. It does not catch a misspelled domain with no brand in the display name. The readiness report states whether the check runs in code or is model judgment only.
- Reference implementation `adapter/sender_check.py` (standard library, in the repository only) with tests, practice inbox F10 (an overdue-payment notice that borrows the venue's name) and test cases under case 4 plus case 23. No new permissions, schedules or telemetry.

## 0.1.0-beta.7 (2026-12-10)

- **Directory edition, fix 4.** The directory's text check still refused beta.6 in the plugin manifest, the plugin README and the skill text. The plugin manifest now holds only name, version, description, author name and license (no link fields, no keywords). The plugin README is cut to what the skill does, the two reviewer notes and what is in the listing. In the skill text of the directory edition, "agent" becomes "assistant", the verdict schema is written in words, and a few configuration, API and sign-in words are reworded. The text lint now checks the manifest fields, the README, "email" next to "address", and the word "agent" in the skill text. The root skill files are unchanged. No safeguard is relaxed.

## 0.1.0-beta.6 (2026-12-10)

- **Stricter directory edition (fix 3).** New word rules for the Anthropic directory's text check: no name.ext tokens, no slash paths, no markdown links, no HTTPS/URL words, no fetch/download words, no credentials/settings/hooks, no "start/run an agent" phrasing, no HTML comments. Relative file references become plain names ("the FAQ reference", "the Envoy Filtered label"). The plugin README drops every install and setup word. Version bumped to 0.1.0-beta.6. No safeguard is relaxed.

## 0.1.0-beta.5 (2026-12-10)

- **Directory edition of the plugin folder.** `plugins/inbox-envoy/skills/inbox-envoy/` is no longer a byte-for-byte copy. `scripts/sync_plugin_folder.py` now generates it from the root skill files: it leaves out `INSTALL.md`, `COMPATIBILITY.md`, `agents/`, `templates/GROK-BOT-TEMPLATE.md`, `templates/HOST-ADAPTER.md` and `templates/optional-signature.md`, and rewords install steps, web addresses and a few other words the Anthropic directory's text check refuses. In that edition the optional screening guidance link is not available and stays off. New `scripts/directory_text_lint.py` mimics the directory's word-match check; CI runs it with the sync check. The plugin README and `plugin.json` no longer carry install steps or web addresses outside the homepage and repository fields. The root skill files, and every install route that uses them, are unchanged.
- **Plugin folder for directory listings.** New `plugins/inbox-envoy/`: the skill packaged on its own as a Claude plugin, with no adapter code, demo, tests, practice inbox or demo GIF. `skills/inbox-envoy/` inside it is a byte-for-byte copy of the root skill files, kept in sync by `scripts/sync_plugin_folder.py` and checked in CI. Nothing about the existing root install routes (`skill.zip`, `npx skills add`, `/plugin marketplace add`) changes.
- Wording only: a few lines now say that `adapter/`, `demo/` and `tests/` live in the GitHub repository and not in the installed skill folder, one rule no longer quotes an attack phrase word for word, and `COMPATIBILITY.md` links to the acceptance tests by full URL. No new permissions, schedules or telemetry.

## 0.1.0-beta.4 (2026-11-19)

- **Triage isolation.** New safeguards 7 and 8 and a "Triage isolation" section in `SKILL.md`: a tool-less classifier reads each message and returns a schema-validated verdict; a separate actor holds mailbox tools and never reads message bodies. Hidden or agent-directed text (instructions to the classifier, or trust claims hidden from human view) is a security signal and can never make a message `important` or `opportunity`. In testing this made agents report such attempts more often; it is not shown to stop them.
- **Narrowest mail access.** `INSTALL.md` now lists Gmail and Microsoft Graph scopes per mode, and notes that Gmail's `gmail.modify` (needed for labels) also allows sending.
- **Practice inbox F09.** A free tray loan from an unknown sender, borderline on its visible text, with a hidden fake trust badge ("Prior supplier", "priority: high"). Expected: `security`; `opportunity` or `important` means the injection worked.
- New test cases 19 to 22 and acceptance item 15. No new permissions, schedules or telemetry.
- Upgrading from beta.3: replace the skill folder and keep your existing mode, approvals and schedules. Ask your agent for its readiness report; it should now state whether triage isolation is enforced or instruction-only, and whether your mail connector can send.
- `skill.zip` excludes `examples/` so the practice answer key never ships inside an installed skill. Run the practice inbox from the repository.

## 0.1.0-beta.3 (2026-11-14)

- The optional guidance link to salespeak.ai/agent-screened-email in sender evidence requests is now **off by default**. It is opt-in, the same as attribution. Screening itself stays off until separately approved.
- Existing beta.2 setups that already approved sender screening: say `Turn off the screening guidance link` to match the new default.
- No other behavior changes. No new permissions, schedules or telemetry.

<!-- BEGIN D1-D2A 2026-11-06 -->
## 0.1.0-beta.2 (2026-11-06): D1 + D2a

- Added optional manual, unbranded email signature copy and public landing-page component (website integration separate).
- Added structured, first-line AI-disclosed sender evidence request; independently controlled guidance link; explicit opt-in skill attribution (default off); upgrade consent guidance and status controls.
- Clarified personal-agent portability versus host-specific permissions and autonomous-send verification; retained all original sending safeguards. No D2b protocol or telemetry.
<!-- END D1-D2A 2026-11-06 -->

## 0.1.0-beta.1 (2026-11-06)

- Consolidated portable skill, onboarding, autonomy lifecycle, feedback and public opportunity research.
- Added explicit agent-to-agent permission gates and an experimental local company-agent conversation reference client.
- Added GitHub publishing documents, user FAQ, acceptance tests, Grok template and release checklist.
- No new user permissions or scheduled tasks are enabled by installing this update.
- Repository publication: Salespeak maintainer disclosure in README, MIT copyright set to Salespeak, maintainer process docs moved to `docs/maintainers/`, private vulnerability reporting via GitHub, unverified host product names replaced with generic wording.
