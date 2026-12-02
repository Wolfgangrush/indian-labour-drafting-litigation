# 🇮🇳 Indian Labour Law Drafting — Gemini CLI Port

> The same `indian-labour-drafting` pipeline you know, now invokable from Gemini CLI. **Same 6-agent pipeline. Same canonical agent specs. Same filing-grade output. Different LLM brain.**

**Version:** Gemini port 2026-05-24 · **License:** MIT · **Publisher:** wolfgang_rush

---

## What this port adds

```
indian-labour-drafting/
├── .claude-plugin/                  ← Claude plugin manifest (unchanged)
├── agents/                          ← Canonical 6-agent specs (unchanged · single source of truth)
├── skills/                            ← case-type templates (unchanged)
├── .gemini/                         ← NEW
│   └── commands/
│       ├── reader.toml · format.toml · drafter.toml
│       ├── verifier.toml · refiner.toml · overseer.toml
│       └── pipeline.toml             ← runs all 6 sequentially
├── GEMINI.md                        ← NEW · auto-loaded context
└── README_GEMINI.md                 ← NEW · this file
```

Each Gemini command reads its canonical spec from `agents/<name>/<name>.md` via shell injection at call time — `.md` files remain the single source of truth.

---

## Install — 4 steps

### Step 1 — Install Gemini CLI and `.docx` rendering prerequisites

Requires Node.js 20+ ([download](https://nodejs.org/)), **Pandoc** (<https://pandoc.org/installing.html>), and **Python 3.9+ with `python-docx`** (for `skills/_labour_drafting_base/pair_md_to_docx.py`, the cross-platform Markdown-to-`.docx` pairing helper):

```bash
npm install -g @google/gemini-cli
gemini --version
pip install -r requirements.txt
# or: pip install .
```

### Step 2 — Set your API key

Get one from [Google AI Studio](https://aistudio.google.com/apikey).

**For client work → enable PAID billing first** (free tier sends prompts into training).

```bash
echo 'export GEMINI_API_KEY="paste-your-key-here"' >> ~/.zshrc
source ~/.zshrc
```

### Step 3 — Prepare your case folder

```
<case-folder>/
├── state-config.md + case-config.md           ← advocate-supplied (required)
├── laws/                            ← put required statute PDFs here
└── <documents>.pdf                  ← case documents
```

### Step 4 — Launch Gemini CLI from the plugin folder

```bash
cd "indian-labour-drafting"
gemini
```

Gemini auto-loads `GEMINI.md` + all 7 slash commands.

---

## Use — the 7 commands

| Command | Stage | Output |
|---|---|---|
| `/reader <folder>` | 1 | `case-facts.md` |
| `/format <folder>` | 2 | `format-shell.md` |
| `/drafter <folder>` | 3 | `draft-v1.docx` |
| `/verifier <folder>` | 4 | `verification-report.md` |
| `/refiner <folder>` | 5 | `draft-v2.docx` |
| `/overseer <folder>` | 6 | `opposing-notes.md` + `final-draft.docx` |
| `/pipeline <folder>` | all | runs 6 sequentially |

---

## Privacy

- Case documents you load into `<case-folder>/` are sent to the AI model you use (Gemini or Claude), and the model sees real names, numbers, and figures.
- `[Placeholder]` labels in `case-facts.md` are a drafting aid, **NOT** a privacy control (no automatic pseudonymisation runs). If confidentiality requires it, remove or mask client identifiers before loading documents (you can optionally use the separate [pseudonymisation-gateway](https://github.com/Wolfgangrush/pseudonymisation-gateway) repository by hand beforehand as a manual step).
- ✅ **Gemini paid tier** → templates, study, public-record / consented matters
- ✅ **Local Ollama** (via parent `ailawfirm-india` CLI) → real client matters under BCI Rule 17
- ❌ **Gemini free tier** → never for client work
- ❌ **Any cloud LLM** for client data without consent + DPA → breach of BCI Rule 17 + Advocates Act §35

---

## Forum support

**Forum:** State Industrial Court / Labour Court / Conciliation Officer / Industrial Tribunal / Authority under the applicable state Shops & Establishments Act

**Case types covered (10 skills in `skills/`):** `id-act-section-10-reference-draft` (Section 10 ID Act 1947 reference) · `id-act-section-2a-application-draft` (Section 2A(2) ID Act 1947 direct workman application) · `labour-court-claim-statement-draft` (Labour Court / Industrial Tribunal Statement of Claim) · `posh-internal-complaint-draft` (POSH Act 2013 Section 9 Internal Committee complaint) · `shops-establishments-show-cause-reply-draft` (State Shops and Establishments Act show-cause reply) · `gratuity-claim-controlling-authority-draft` (Payment of Gratuity Act 1972 Controlling Authority claim) · `epf-determination-challenge-draft` (EPF Act 1952 Section 7A determination appeal) · `esic-section-75-application-draft` (ESI Act 1948 Section 75 EI Court application) · `minimum-wages-claim-draft` (Minimum Wages Act 1948 Section 20 claim) · `industrial-employment-standing-orders-certification-draft` (Industrial Employment (Standing Orders) Act 1946 certification draft)

---

## What this port does NOT do

- Does **NOT** modify any existing file in the plugin
- Does **NOT** replace the Claude port
- Does **NOT** invent its own agent specs (reads canonical `.md` at call time)
- Does **NOT** route around BCI Rule 17 / DPDP Act 2023

---

## ⚖️ Compliance

Same Supreme Court e-Committee alignment as the Claude port: *"AI and digital tools must be used as supportive instruments and should not be allowed to override judicial reasoning."* — Justice Rajesh Bindal, April 2026.

Every draft must be advocate-owned and human-verified before filing.

---

## ⚠️ Third-party CLI tools — user assumes all risk

The publisher does NOT recommend Gemini CLI specifically, receives no compensation from Google, and verifies no claims about Gemini's privacy posture. Use of this Gemini port is at your own risk under MIT license + Google's Gemini API terms.

---

`चलिए शुरू करें · Let's begin.` 🙏
