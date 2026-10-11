# Prosper privacy policy (DRAFT, not legal advice)

> Draft for a lawyer to review. Replace [bracketed] items. **[CONFIRM]** marks a fact the owner must verify against the running service before publishing. Written for a service run by one person or small company; check GDPR/UK GDPR, CCPA and your own country's law. **[CHECK]**

**Who we are:** [Company], [address], [contact email]. We are the controller of the data below.

## The short version
Prosper runs on your own machine. Your projects, generated games and AI provider keys stay on it. We receive only what is needed to sell, activate and deliver your licence.

## What we collect and why
| Data | Source | Why | Legal basis (GDPR) |
|---|---|---|---|
| Email, name, payment status, subscription id | Checkout (processed by Stripe; we do not see card numbers) | Take payment, issue your PIN, support | Contract |
| PIN, machine fingerprint, customer name you type, activation times | Prosper to our activation server | Enforce seats, keep your licence valid | Contract / legitimate interest |
| Licence reference inside your downloaded copy | Built at download | Trace leaked copies | Legitimate interest |
| Download events (PIN, platform, day, IP address) | Download service | Limit abuse | Legitimate interest |
| Support emails | You | Help you | Contract / legitimate interest |
| Bank-transfer details (name on the transfer, reference) | Bank | Match payments | Contract |
| Donated builds (only if you opt in): game descriptions, pipeline-written code, test results, repair attempts, with keys, emails, user-name folders and IPs removed | Settings → Share my builds | Train Prosper's models | Consent (withdrawable) |
| Applicant / waiting-list email, if you applied | Checkout | Free-for-life and launch offers | Consent / legitimate interest **[CONFIRM how applicants were told]** |

The machine fingerprint is a one-way hash of machine details, not your name. **[CONFIRM]**

## What we do not collect
Your game prompts, projects, generated code, or AI provider keys are not sent to us. Prosper does not send usage analytics to us by default. **[CONFIRM: no outbound analytics; error reporting (Sentry) only runs if you set your own DSN.]** Sharing your builds to help train Prosper's models is optional, off by default, and works only after you tick the consent box in Settings. You can download exactly what would be shared as a .json file, donate it, and withdraw later; withdrawing deletes what you donated from our server. A donation is stored under your licence reference so we can find it to delete it. Models trained with donated builds are free for Prosper users only. **[CONFIRM retention and who can access donated data; CHECK that a licence-linked donation is acceptable under your privacy law]**

## AI providers
Prompts and code go from your machine to the model providers you choose, with your keys. Their privacy terms apply, not ours.

## Who receives data
Stripe (payments), our hosting provider [name, country], our email provider [name]. We do not sell personal data. **[CONFIRM list]**

## International transfers
[If you or your processors are outside the customer's region, name the safeguard, e.g. standard contractual clauses.] **[CHECK]**

## How long we keep it
Licence and payment records: [for example 7 years, for tax law **CHECK**]. Download logs: [90 days]. Support email: [2 years]. Applicant list: until the offers end plus [12 months].

## Your rights
Access, correction, deletion, restriction, portability, objection, and withdrawal of consent, subject to law and to our duty to keep tax records. Email [contact]. You can complain to your data protection authority. We do not make automated decisions with legal effect, except that a failed licence check stops templates opening (see the licence, section 5).

## Children
Prosper is not for children under [16]. **[CHECK]**

## Changes
We will post changes here and date them. Last updated: [date].
