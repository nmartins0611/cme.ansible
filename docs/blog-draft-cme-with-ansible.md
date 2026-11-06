# When the Patch Isn't Ready: Turning CVE Mitigations into Ansible

**Author:** Nuno Martins
**Date:** 22 August 2026
**Reading Time:** ~7 min

CVE tells you what is broken. CWE tells you what class of mistake caused it. Neither tells you whether the host in front of you is actually harder to exploit than the advisory implies, or how to prove that to an auditor at 2 a.m.

That gap is what Common Mitigation Enumeration (CME) is for, and Ansible is what makes it operational.

---

## The problem it solves

A critical CVE drops. The scanner lights up. The ticket says 9.8. Someone asks whether we are exposed.

What happens next is usually a scramble. Security maps the CVE to "whatever hardening we think we have." Engineers SSH into a handful of hosts and run `getenforce`, `sysctl`, `update-crypto-policies --show`. Remediation is a mix of tribal knowledge and copy-paste. The report, if there is one, is a pass/fail spreadsheet with no number attached to residual risk.

CVSS environmental scoring was supposed to help here. In practice almost nobody uses it, because it asks an analyst to guess. "Our sandbox is pretty good, so I'll mark Confidentiality as Low." That is not a measurement. That is a feeling with a dropdown.

Meanwhile the host might already have ASLR, SELinux enforcing, kernel lockdown, and a FUTURE crypto policy. Those controls change how hard the CVE is to exploit. They do not show up in the ticket.

Patching remains the fix. CME does not pretend otherwise. What it does is name the compensating controls, score them deterministically, and give Ansible something concrete to verify and apply while you wait for the vendor package.

---

## What CME actually is

Think of CVE, CWE, and CME as three layers of the same conversation:

| Identifier | Answers |
|---|---|
| **CVE** | Which specific vulnerability is this? |
| **CWE** | What class of weakness caused it? |
| **CME** | Which defensive controls reduce the blast radius, and by how much on the CVSS vector? |

Each CME entry is a structured record, not a slide. CME-301 (SELinux Enforcing) is a good example. It carries a unique ID, a D3FEND-aligned tactic (Harden), a control layer (OS/Kernel), the CWE classes it mitigates (CWE-269, CWE-284, and others), machine-runnable verification commands (`getenforce` should return `Enforcing`), and the CVSS metrics it changes:

- Scope: Changed → Unchanged (a compromised process stays inside its SELinux domain)
- Confidentiality: High → Low (it cannot read files outside policy)
- Integrity: High → Low (it cannot rewrite what it is not labelled for)

The taxonomy currently holds **118 controls**, covering kernel hardening, MAC, crypto policy, syscall filtering, container isolation, credentials, protocol hardening, detection, patching, and recovery. MITRE D3FEND supplied the tactic backbone (Harden, Isolate, Detect, Evict, plus Restore). CME diverges where D3FEND stays generic: every entry has to map to a specific CVSS vector change, or it does not belong.

The source of truth is one JSON file per control in `data/entries/`. A FastMCP server loads those files into SQLite (laptop) or PostgreSQL (shared). You can browse the public catalog at [cmetaxonomy.org](https://cmetaxonomy.org), or point an agent or an Ansible module at `https://cmetaxonomy.org/mcp`.

The MCP tools that matter for this story:

- `get_mitigations_for_weakness` — "this CVE is CWE-119, what controls apply?"
- `get_mitigations_for_cvss_vector` — "this vector has AC:L and S:C, what attenuates those metrics?"
- `calculate_attenuation` / `simulate_cve_risk` — feed in the controls that are actually active on the host, get a modified vector back

That last part is the lookup table environmental scoring never had. You do not guess. You ask: these CME IDs are active; rewrite the vector.

---

## Where Ansible comes in

A taxonomy you cannot execute is a wiki. The `cme.controls` collection is how the wiki becomes a job.

Every CME entry generates an Ansible role of the same ID (`cme_301` for CME-301). A generator (`scripts/generate_collection.py`) reads the JSON and writes the role tree, so the collection stays in lockstep with the taxonomy. You do not hand-maintain 118 copies of verify logic.

Each role has two jobs, and they stay separate on purpose:

| File | What it does | Impact |
|---|---|---|
| `tasks/verify.yml` | Runs the CME verification commands, records passed/failed | Read-only |
| `tasks/main.yml` | Converges the host to the desired state, then re-verifies | Changes the system |

SELinux remediation is ordinary Ansible. Packages via `ansible.builtin.package`, mode via `ansible.posix.selinux`. ASLR is a `sysctl`. Crypto policy is `update-crypto-policies`. Nothing exotic. The value is that the check, the fix, and the CVSS claim all come from the same CME ID.

Not every control can be auto-remediated, and the collection is honest about that. Firewall rules are org-specific. Container isolation depends on the orchestrator. Application input validation lives in code. Those roles verify and set `manual_remediation_required`. Hardware and compile-time controls (Secure Boot, FIPS, LUKS) emit a message and fall through. I would rather a role refuse than pretend it flipped a BIOS bit.

Profiles group controls by intent:

- **minimal** — 25 high-confidence kernel, MAC, and crypto controls. Start here. Zero drama.
- **rhel9_baseline** — remediable Red Hat baseline
- **container_host** — syscall and runtime isolation
- **full** — all 118, including verify-only entries

You can also hand it a YAML list of `cme_101`, `cme_301`, `cme_601` and call that a profile. Skip flags and per-control defaults (`cme_401_crypto_policy: FIPS`) live in host_vars like any other collection.

Two custom modules close the loop with the MCP server:

**`cme_query`** takes a CVSS vector and/or CWE IDs, talks JSON-RPC to the MCP endpoint, and returns the CME IDs that match. The CVE response playbook writes those IDs out as a dynamic profile. You stop maintaining a spreadsheet of "which hardening applies to this week's CVE."

**`cme_score`** takes the list of controls that actually passed verification and asks the MCP server (or a local SQLite copy) to calculate attenuation. Optional `base_score` and `base_vector` turn that into a full risk simulation: original 9.8, modified vector, modified score. If the MCP is unreachable, the same math can run offline against `data/cme.db`.

---

## The closed loop

The playbook people actually care about is `cve_response.yml`. Five plays, one CVE.

**Phase 1 — Query.** Localhost calls `cme_query`. The result becomes a profile on disk, tagged with the CVE ID.

**Phase 2 — PRE verify.** Every matched role's `verify.yml` runs across the inventory. Results land in `cme_results` as passed/failed facts. Nothing changes.

**Phase 3 — Remediate.** Each control is included through a block/rescue wrapper. One role failing does not abort the rest of the fleet.

**Phase 4 — POST verify + report.** Same verification path again. Newly passed IDs are the remediation gain. Per-host HTML reports drop out of a Jinja template, delegated to localhost.

**Phase 5 — Score.** `cme_score` sends the PRE and POST active lists to the MCP server. The summary is the sentence the ticket was missing: this many controls were already protecting you, this many we just turned on, and here is what that did to the vector.

On Ansible Automation Platform the same loop is a workflow, not a CLI one-liner. `configure_controller.yml` stands up the org, a custom MCP credential type, project, inventory, execution environment, job templates, and a **Full Compliance Cycle** workflow:

```
Verify Posture → Approve Remediation → Remediate → Posture Report + Score
```

The approval node is the point. Read-only audit is cheap. Changing sysctl, SELinux, and crypto policy is not. AAP's RBAC and the job audit trail are what make this something a security team can sign, rather than a script someone ran from a laptop.

Event-Driven Ansible is the front door. A scanner webhook (Qualys, Tenable, Rapid7, RHACS, whatever speaks HTTP) hits an EDA rulebook. The rulebook launches `cve_response.yml` with `cve_id`, `cvss_vector`, and `cwe_ids` as extra vars. From there the playbook does not care who asked. The survey on the CVE Response job template covers the manual path: paste the CVE, paste the vector, go.

Drift is the quieter sibling. `drift_check.yml` saves a baseline of which controls passed, then later tells you which ones fell over. EDR uninstalled, SELinux flipped to permissive, a well-meaning sysctl "optimization." When a control disappears, the environmental score should spike. That is the whole point of treating mitigations as facts instead of folklore.

---

## What this looked like on a real host

I ran the minimal profile against a RHEL 9 VM.

- PRE: 12 of 25 controls passed (48%)
- POST: 15 of 25 (60%)
- Three came up automatically: kernel module loading restrictions, kexec restriction, crypto policy
- The remaining failures were the ones you cannot Ansible from userspace: Secure Boot, FIPS, LUKS, compile-time hardening

That is a less cinematic number than a marketing deck wants. It is also the honest one. The collection will not invent a 100% score by skipping the controls that need a reboot or a firmware change. What you get instead is a report that says exactly which metrics moved, which CME IDs contributed, and which ones still need a human.

On the query side, feeding a 9.8 network CVE with a CWE like CWE-829 through `cme_query` typically returns a large set (often 50-plus candidates). Not all of those are equally relevant to the exploit path. The collection applies what it can; mechanism-alignment (does ASLR actually help an authorization bug?) is still a judgment the taxonomy and the operator share. The MCP gives you candidates and math. It does not replace reading the advisory.

---

## How the pieces fit

```
Scanner / analyst
        │
        ▼
Event-Driven Ansible  ── extra vars: CVE, vector, CWEs
        │
        ▼
cme_query  ──────────►  CME MCP  (taxonomy + CVSS math)
        │
        ▼
dynamic profile  →  verify  →  [approval]  →  remediate  →  verify
        │                                              │
        └────────────── cme_score ◄────────────────────┘
                              │
                              ▼
                    HTML report + modified vector
                    attached to the ticket
```

CME knows what the controls are and how they rewrite a CVSS vector. Ansible knows how to check them, apply the ones that are safe to apply, and produce evidence. AAP adds the parts security teams actually get asked about in an audit: who ran it, against which inventory, after whose approval, with which extra vars.

If you already live in Ansible Automation Platform, this is not a new product to deploy. It is a collection, an execution environment built from `ee-minimal-rhel9`, and a workflow template. The MCP server can be the public instance or a Docker Compose stack next to Controller.

---

## What this is not

It is not a substitute for `dnf update`. Compensating controls buy time and shrink blast radius. They do not patch the bug.

It is not a claim that every 9.8 becomes a 4.2. Attenuation depends on which controls are actually active on that host, and whether they address the CVE's mechanism. A control that raises Attack Complexity for memory corruption does nothing for a missing authorization check where the attacker is already an admin.

It is not finished coverage. Application-layer and Windows entries exist; some are verify-only. The taxonomy grew from CWE gap analysis against Red Hat's flaw data, and it will keep growing the same way: find an uncovered weakness class, add the control, regenerate the roles.

---

## Where to go next

If you want to poke at this without standing up AAP first:

1. Browse the catalog: [cmetaxonomy.org](https://cmetaxonomy.org)
2. Clone the repo and run a read-only audit: `ansible-playbook playbooks/verify.yml -e cme_profile=minimal -i inventory.yml`
3. Point `cme_score` at the MCP endpoint (or a local `cme.db`) after verify, and look at the modified vector
4. On Controller, run `configure_controller.yml` and start with **CME — Verify Posture**. Leave remediation behind the approval node until you have seen a PRE report you trust
5. Wire a scanner webhook to EDA when the manual loop is boring enough that you want it to start itself

The Ansible collection lives at [github.com/nmartins0611/cme.ansible](https://github.com/nmartins0611/cme.ansible). The longer operational write-up is `docs/README-CME-Compliance.md` in that repo. The CME taxonomy fork remains at [github.com/nmartins0611/cme](https://github.com/nmartins0611/cme).

The useful shift is small: stop treating "we have hardening" as a story, and start treating it as a fact Ansible can check, a change Ansible can make, and a CVSS delta you can attach to the CVE that started the conversation.
