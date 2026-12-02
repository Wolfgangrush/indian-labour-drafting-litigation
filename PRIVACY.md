# Privacy Policy

The wolfgang_rush plugin family — including this plugin — operates under a single, canonical privacy policy maintained at the publisher's marketplace repository.

**Canonical Privacy Policy:**
https://github.com/Wolfgangrush/wolfgang-rush-marketplace/blob/main/PRIVACY.md

Please refer to that document for the authoritative statement on data collection (none), data flow (local execution + Anthropic Claude API only), source-code transparency (MIT licensed, fully open), and professional-confidentiality considerations for advocates and law-firm users.

---

**Plain summary** (non-binding — the canonical document linked above governs):

1. This plugin does not collect, store, or transmit any user data to the Publisher.
2. The plugin runs locally inside the user's Claude Code (or Gemini CLI) installation, and sends loaded case-folder contents to the AI model you use (Anthropic Claude or Google Gemini).
3. User case-folder contents flow between the user and the chosen AI model API (for Claude Code, Anthropic's Claude API per https://www.anthropic.com/legal/privacy). The AI model sees real names, numbers, and figures present in the case folder and in `case-facts.md` / `case-config.md`.
4. This plugin performs **no automatic pseudonymisation**. Any `[Placeholder]` labels in `case-facts.md` are a drafting aid, **NOT** a privacy control (real-value mappings sit in `case-facts.md`, which downstream agents read). If confidentiality or POSH Section 16 requires it, remove or mask client identifiers before loading documents into the case folder; you can optionally use the separate [pseudonymisation-gateway](https://github.com/Wolfgangrush/pseudonymisation-gateway) repository by hand beforehand as a manual step.
5. The Publisher operates no server, telemetry, analytics service, or data-collection infrastructure of any kind in connection with this plugin.
6. Users handling privileged client material should make supply-of-content decisions consistent with Section 132 of the Bharatiya Sakshya Adhiniyam 2023 / Section 126 of the Indian Evidence Act 1872 and applicable bar-council confidentiality rules.

---

**Publisher:** Rushikesh R. Mahajan, publishing as wolfgang_rush
**Contact:** advrushikeshravindramahajan@gmail.com
**License:** MIT (see LICENSE in this repository)
