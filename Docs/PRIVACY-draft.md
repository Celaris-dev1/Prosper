# Prosper privacy policy (DRAFT, not legal advice)

> Draft for a lawyer to review. Replace [bracketed] items. **[CONFIRM]** marks a fact the owner must verify against the running service before publishing. Written for a small Nigerian business that also sells abroad; check the NDPA 2023 and the law of the countries where customers live. **[CHECK]**

**Who we are:** Prolu, Nigeria, [registered address], prosper@omucloud.co. We are the controller of the data below. The main law is the Nigeria Data Protection Act 2023 (regulator: the Nigeria Data Protection Commission); customers elsewhere may have rights under their own law (for example the GDPR). **[CHECK: whether Prolu must register as a data controller of major importance, and appoint a data protection officer]**

## The short version
Prosper runs on your own machine. Your projects, generated games and AI provider keys stay on it. We receive only what is needed to sell, activate and deliver your licence.

## What we collect and why
| Data | Source | Why | Legal basis (GDPR) |
|---|---|---|---|
| Email, name, payment status, subscription id | Checkout (processed by Stripe or Paystack; we do not see card numbers) | Take payment, issue your PIN, support | Contract |
| PIN, machine fingerprint, customer name you type, activation times | Prosper to our activation server | Enforce seats, keep your licence valid | Contract / legitimate interest |
| Licence reference inside your downloaded copy | Built at download | Trace leaked copies | Legitimate interest |
| Download events (PIN, platform, day, IP address) | Download service | Limit abuse | Legitimate interest |
| Support emails | You | Help you | Contract / legitimate interest |
| Bank-transfer details (name on the transfer, reference) | Bank | Match payments | Contract |
| Donated builds (only if you opt in): game descriptions, pipeline-written code, test results, repair attempts, with keys, emails, user-name folders and IPs removed. Stored with a random receipt number, not with your name, email, PIN or licence | Settings → Share my builds | Train Prosper's models | Consent (withdrawable) |
| Applicant / waiting-list email, if you applied | Checkout | Free-for-life and launch offers | Consent / legitimate interest **[CONFIRM how applicants were told]** |

The machine fingerprint is a one-way hash of machine details, not your name. **[CONFIRM]**

## What we do not collect
Your game prompts, projects, generated code, or AI provider keys are not sent to us. Prosper does not send usage analytics to us by default. **[CONFIRM: no outbound analytics; error reporting (Sentry) only runs if you set your own DSN.]** Sharing your builds to help train Prosper's models is optional, off by default, and works only after you tick the consent box in Settings. You can download exactly what would be shared as a .json file, donate it, and withdraw later; withdrawing deletes what you donated from our server. A donation is stored under a random receipt number that only your copy of Prosper holds: we do not link it to your name, email, PIN or licence, which also means we cannot find it for you if you lose the receipt. Withdrawing from Settings deletes it using that receipt. Models trained with donated builds are free for Prosper users only. **[CONFIRM retention and who can access donated data; CHECK that a licence-linked donation is acceptable under your privacy law]**

## AI providers
Prompts and code go from your machine to the model providers you choose, with your keys. Their privacy terms apply, not ours.

## Who receives data
Stripe and Paystack (payments), our hosting provider [name, country], our email provider [name]. We do not sell personal data. **[CONFIRM list]**

## International transfers
[If you or your processors are outside the customer's region, name the safeguard, e.g. standard contractual clauses.] **[CHECK]**

## How long we keep it
Licence and payment records: [for example 7 years, for tax law **CHECK**]. Download logs: [90 days]. Support email: [2 years]. Applicant list: until the offers end plus [12 months].

## Your rights
Access, correction, deletion, restriction, portability, objection, and withdrawal of consent, subject to law and to our duty to keep tax records. Email prosper@omucloud.co. You can complain to the Nigeria Data Protection Commission or to your own data protection authority. We do not make automated decisions with legal effect, except that a failed licence check stops templates opening (see the licence, section 5).

## Children
Prosper is not for children under [16]. **[CHECK]**

## Changes
We will post changes here and date them. Last updated: [date].
