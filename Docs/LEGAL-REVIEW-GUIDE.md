# Legal review guide (start here)

Six documents (this one and five drafts), all drafts, none reviewed by a lawyer.

| File | What it is | Status |
|---|---|---|
| `EULA-draft.md` | Licence a customer accepts to install Prosper | v0.2, updated for free plans, 72 h check, 7-day grace, AI providers, beta |
| `TERMS-draft.md` | Who owns the games Prosper makes, credits, acceptable use, payment | v0.1, unchanged, needs the lawyer's liability/law sections |
| `PRIVACY-draft.md` | What data we collect and why | new, has **[CONFIRM]** facts to verify |
| `FREE-PLANS-AND-REFUNDS-draft.md` | Free-for-life (person's life), the first-100 offer (no date; ends when the 100th person uses the code), cancellation, refunds | new, refund policy not chosen yet |
| `THIRD-PARTY-draft.md` | Outline of open-source and asset licences | outline only, needs a generated list |
| (this file) | Questions and risks | |

## How the product works (what the documents must match)
- Prosper is installed and run by the customer on their own machine. Prompts and generated games stay local; AI model calls go to providers the customer configures, with their own keys.
- Activation: PIN + machine fingerprint + typed name go to our server; we return a signed licence token (valid about a year) and the template decryption key. The app re-checks about every 72 hours and tolerates 7 days offline.
- Each download is stamped with a licence reference to trace leaks.
- Payments: Stripe subscriptions (monthly) and bank transfer for a fixed term.
- Free PINs: lifetime (one per applicant) and a shared launch code (first 100, 60 days each).
- Expired, unpaid or revoked licences stop opening the templates; the customer's games are not deleted.

## Decisions the owner must make before the lawyer can finish
1. **Registered address of Prolu** (company name, Nigeria and support email prosper@omumail.co are now filled in). Is Prolu a registered company (CAC) or a sole trader? The documents say "a business based in Nigeria".
2. **Refund rule** (FREE-PLANS section 5).
3. ~~What "free for life" means~~ Decided: the life of the person; Solo plan. The lawyer should check the wording.
4. **Whether to list the checkout applicants as consenting** to be emailed or tracked (PRIVACY, applicant row).
5. **Liability cap** amount, including for free licences.
6. **Other countries you will sell in** (EU/UK consumer rights change section 5 of the EULA and the refund text). Nigeria is the home law.

## Risks to ask the lawyer about
- **Hard stop on a failed licence check** (EULA 5): acceptable under consumer law in your target countries?
- **"For life" promise** and what happens if you shut down or change the product.
- **Reverse-engineering ban** (EULA 2): permitted exceptions differ by country (EU software directive).
- **Per-copy watermark**: does it count as personal data (PRIVACY says no name, only a licence reference, which still links to a customer).
- **AI output ownership** (TERMS 2): the terms do not promise copyright and say so; is that enough?
- **Provider terms**: some AI providers restrict using their output in competing products or for training; customers choose the providers, but the EULA places that on them. Is that enough? Separate issue: exporting your own builds as training data (`Docs/PROSPER-2B-DATASET.md`) is limited by the same provider terms. Do not train on those builds without checking.
- **Opt-in build donation for training** (planned, not built): needs its own consent text before launch.
- **Name "Prosper"**: run a trademark search in your sales countries before you spend on branding.
- **Asset licences**: CC-BY credits must survive in every shipped game; generated 3D models and AI images may have unclear rights.
- **Selling via Stripe, Paystack and bank transfer**: Nigerian VAT (7.5%) and invoicing rules for digital goods, and tax for sales abroad. **[CHECK]**
- **Nigeria-specific**: NDPA 2023 registration and DPO duties, consumer-protection rules (FCCPC), and whether the EULA's foreign-law carve-outs are right.
- **Code-signing and app notarization** are not legal documents but affect what users see: unsigned installers show warnings on Windows and Mac.

## Not covered
Cookie or website terms (a marketing site needs its own), a data processing agreement for business customers (Team/Studio plans), accessibility statements, export controls.
