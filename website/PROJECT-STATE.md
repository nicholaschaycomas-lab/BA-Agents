# BA Agents website

## Approved scope

Audience: nontechnical Business Agents on Windows and Mac, able to install software. Success: independently install paid ChatGPT or Claude, configure scoped permissions, reach the agent interface, and copy/run a workflow. No branding. Restrained professional design. No incremental spending. Existing paid accounts may be used, but API credit is not assumed.

GitHub nicholaschaycomas-lab/BA-Agents is the content source. Claude authors workflows; an agent previews and publishes approved releases. Library must grow beyond four workflows.

Access requires verified mailbox ownership and exact approved organizational domain. Owner approves unfamiliar domains; evidence-backed AI approval is allowed but requires an implemented review process. Substring matching is insufficient. User reviews visual prototype before expansion and explicitly approves launch.

## Delegation and approvals

Primary reviewer: GPT-6 Astra Medium. Implementation: GPT-6.2 Sol Medium subagents. Approaches and completion require primary approval. Technical escalation: GPT-6.2 Astra Medium.

## Current work, 2026-11-26

- Platform research complete enough to approve Cloudflare Workers Free + Firebase Spark as technical direction. Account setup, real email delivery and free quotas require verification before launch. No deployment authorized yet.
- journey_design delivered the reviewed local prototype in prototype/. Visual direction approved on 2026-11-28.
- platform_research delivered the reviewed local access scaffold in access/. Live account verification pending.
- publishing_plan delivered the reviewed content adapter in content/. Static release packager approach subsequently approved as independent work while visual approval is pending.
- Hourly heartbeat automation complete-ba-agents-website is active. Continue existing work without duplicates; pause when genuinely complete.

## Goals

1. Platform/access feasibility and approach.
2. Beginner journey.
3. Visual prototype and user review.
4. Restricted access, tested.
5. Full guides and growing library after design approval.
6. GitHub preview/publishing workflow.
7. Cross-platform, security, accessibility validation and approved launch.

## Next checkpoint

The owner approved the visual direction on 2026-11-28 and asked to remove Claude Cowork. Supported setup and workflow destinations are ChatGPT Codex and Claude Code on Windows and Mac. The design expansion gate is cleared. Launch still requires explicit approval. Reuse the loopback preview at http://127.0.0.1:7862/ if healthy.

## Reviewed checkpoint

- Parent approved bounded prototype after browser checks of navigation, Mac setup selection, copy feedback, corrected empty toast and accessible numbering. All six OS/app paths were checked by the subagent. One complete case-reference workflow is interactive; other workflow cards are illustrative. User visual approval still pending.
- Parent approved local access scaffold after 10 passing cryptographic/auth flow tests. Agent also verified real local workerd routes: public sign-in 200, page redirect 303, direct asset GET/HEAD 401, cross-origin form 403. Real accounts and live email delivery remain unverified.
- Parent approved content adapter and publishing runbook after six passing tests and review. Catalog includes four workflows and Field Guide at commit d339f5b4e64e65430c920f71027db04d4fbb6e7c. SHA-256 103cdc311fa5b2e1acfda61d48980abd37cd17618152725f8a22a7db8e511db4.
- Existing subagents resumed successfully after prior usage-limit errors. All were GPT-6.2 Sol Medium. Bounded deliverables approved; full goals 3, 4 and 6 remain incomplete until user review/integration/live checks.
- Next owner inputs: visual approval or requested changes; initial approved organizational domains; monitored access-request inbox; owner-controlled Cloudflare Workers Free and Firebase Spark setup.
- No deployment performed. Integration, full guides, screenshots, browser/device validation, unfamiliar-domain review process, release packaging and launch approval remain.
- plans/one-paste-setup-plan.md (the BA AI Kit) was approved by the owner on 2026-11-28 in a Claude session. Claude leads its build; this heartbeat does not build the kit. Publishing it (plan phase P7) comes later.

## Hourly continuation checkpoint

- Preview responds HTTP 200 at port 7862. Visual approval request remains unanswered; avoid repeating routine notifications.
- Parent approved an independent static release packager approach and completion by the existing publishing_plan subagent (GPT-6.2 Sol Medium). Files: content/package_release.py, content/test_package_release.py, updated content/PUBLISHING.md.
- Parent reviewed implementation and reran all 15 content tests successfully (6 adapter, 9 packaging). Packaging validates explicit assets, pinned catalog digest/commit, rejects path escapes and reparse points, detects selected credential patterns, and produces deterministic ZIP bytes with a per-asset manifest. Pattern checks do not guarantee absence of all secrets.
- This packages static assets only. Worker code, dependencies, deployment configuration and authentication must be reviewed with the final release. No release ZIP retained, prototype expanded, remote repository changed, or deployment performed during this checkpoint.
- At this checkpoint, owner visual feedback and account/domain inputs were pending.

## 2026-11-28 scope update

- User approved the visual direction and asked to remove Claude Cowork so Claude workflows run in Claude Code. The hourly automation was updated to reflect this approval and supported-app change.
- journey_design removed the Cowork setup choice and updated page copy to direct users to either ChatGPT Codex or Claude Code. Four OS/app paths and copy interactions passed local checks. Parent verified that the loopback preview serves the updated HTML and script.
- The upstream templates for all four current workflows still advertise Cowork in their usage comments. Claude should update those templates and regenerate the published Markdown before the full site release. Preserve the shared co-working rules and their build identifiers. The local prototype copies the current canonical GitHub text.
- Full-library integration can proceed after this visual approval. Live access testing still needs owner accounts, approved domains, and the access-request inbox. Launch approval remains separate.

## Full-library implementation checkpoint

- Parent approved journey_design's catalog-driven library approach. Serve only content/catalog.json from the site path; stage the existing catalog only on loopback for integration testing. Keep stable workflow links, copy canonical text, and retain manual-copy fallback.
- Parent approved platform_research's local Worker integration checks with signed synthetic claims and fixture assets, including the staging catalog. Production account configuration and deployment are outside this test.
- The publishing runbook records the upstream Claude Code cleanup and pinned-source rebuild. A final candidate requires the refreshed upstream content. Existing subagents are handling the two independent local tasks.
