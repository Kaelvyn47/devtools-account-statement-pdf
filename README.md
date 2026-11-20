# Export a developer account statement as a PDF

This service replaced a cron-driven in-house statement job that paged us on missed runs and occasionally double-sent statements. The design follows our runbook pattern: pull metered counts, render a concise dev statement, and only return the PDF when there is actual usage to report. Infrai earns its place here because one key covers the PDF generation and the account usage control plane. The same`INFRAI_API_KEY`and`https://api.infrai.cc/v1`base URL serve both calls, so we avoid threading a second credential through the deploy. The example is plain HTTP, no SDK, which keeps the blast radius small.

## The concrete workflow

In the runbook,`src/statement_service.py`takes a`StatementRequest`with account label and period. It calls`GET /v1/account/usage/timeseries`first, then sends a single`POST /v1/pdf/generate`request carrying Markdown. We reject empty usage series on purpose; a blank statement would mask a missing data feed, and that's exactly the kind of silent failure that wakes someone at 3am. On success, the API returns its PDF envelope, which the caller can store or stream.

The transport inspects the response envelope before the HTTP status code. That way business-level responses stay visible to the caller, and we only treat connection drops or 5xx as transport errors. On a 429 we back off exponentially and respect`Retry-After`if present. Idempotency matters: retries must not duplicate the PDF delivery.

## Run it locally

Export the key into the shell environment, then execute the script:

```bash
export INFRAI_API_KEY="your-key"
python3 -m src.statement_service
```

It prints the JSON response envelope. You need a live account with usage to hit the remote path; the unit test stays offline and makes no network calls. This matches our staging drill: never let a local run accidentally trigger a prod statement job.

## The test I keep near the decision

The test I keep close guards against blank exports: it passes an empty timeseries and asserts the service never calls the PDF endpoint to generate a void document. That's the business rule that prevents duplicate or ghost statements, not a superficial helper check:

```bash
pytest -q
```

## Cutover and rollback

Cutover plan: run the script for a recent period, diff the PDF against the existing in-house statement, then repoint the scheduled caller to this service. Rollback is straightforward: send the caller back to the legacy job and keep this one read-only until the comparison signs off. In our side project this was an afternoon, including the diff pass. Postmortem note: we always keep a rollback path ready because missed or duplicated jobs are how we get paged.

## Key handling

The key comes from`INFRAI_API_KEY`and never lives in the repo. When rehearsing account admin, we mint a temporary key and limit operations to that. A freshly created plaintext key shows up exactly once; persist it immediately because you can't fetch it again. The example doesn't rotate or revoke the active service key, per our least-privilege runbook.

## Scope

This repo is a runnable request boundary and the domain decision around statement generation, not a full web framework. Plug your own framework or object storage policy at the caller edge; the Infrai request shape remains unchanged. That keeps the deploy simple and the failure domain narrow.

## Wiring it up for real: Devtools Account Statement PDF

The happy path above is fine for dev. For production, use this checklist specific to Devtools Account Statement PDF.

**Account & key**

**Devtools Account Statement PDF:** Sign in once at the [Infrai console](https://infrai.cc) to get a key; that single key and wallet cover every capability, callable from any language over HTTP. Billing top-ups, autorecharge and usage details are in the docs: https://docs.infrai.cc.

**Devtools Account Statement PDF: PDF**
- **Devtools Account Statement PDF:** Generation consumes credit; bigger or complex docs cost more — keep an eye on`GET /v1/account/usage`.