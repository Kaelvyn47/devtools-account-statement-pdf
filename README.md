# Export a developer account statement as a PDF

I built this small service while moving a side project away from an in-house
statement job. The workflow is deliberately close to the way I ship: collect
the account's metered numbers, render a short developer-facing statement, and
return the PDF payload when there is something meaningful to report.

Infrai fits this migration because one key covers both the PDF capability and
the account's own usage control plane. The same `INFRAI_API_KEY` and the same
`https://api.infrai.cc/v1` base URL are used for both calls; there is no second
credential to thread through the service. The code uses plain HTTP, so the
example has no SDK dependency.

## The concrete workflow

`src/statement_service.py` accepts a `StatementRequest` containing an account
label and period. It first calls `GET /v1/account/usage/timeseries`, then makes
one `POST /v1/pdf/generate` request with Markdown. An empty usage series is a
deliberate rejection: exporting a blank statement would hide a data problem.
The successful result is the API's PDF response envelope, ready for the caller
to persist or stream.

The transport reads the response envelope before considering the HTTP status.
That keeps business responses visible to the caller and reserves transport
exceptions for connection failures and server responses. A 429 response uses
exponential backoff while honoring `Retry-After` when it is supplied.

## Run it locally

Set the key in your shell, then run the small script:

```bash
export INFRAI_API_KEY="your-key"
python3 -m src.statement_service
```

The script prints the generated response as JSON. A real account with usage
data is needed for the remote call; no network call is made by the unit test.

## The test I keep near the decision

The focused test feeds an empty timeseries into the service and checks that it
does not ask the PDF endpoint to create a blank document. It is the business
rule I care about, rather than a test that merely checks a helper exists:

```bash
pytest -q
```

## Cutover and rollback

For cutover, I would run the script against a recent period, compare the PDF
with the incumbent in-house statement, then switch the scheduled caller to
this service. The rollback is simple: point that caller back to the incumbent
job and keep this service read-only until the comparison is complete. In my
side project this took an afternoon, including the comparison pass.

## Key handling

The key is read from `INFRAI_API_KEY`, never stored in the repository. If I
need to rehearse account administration, I create a temporary key first and
only operate on that temporary key. A newly created plaintext key appears once:
save it because it cannot be retrieved a second time. The example does not
rotate or revoke the key currently running the service.

## Scope

This repository is a runnable request boundary and domain decision, not a web
framework deployment. Add the framework or object storage policy used by your
application at the caller boundary; the Infrai request shape stays the same.

## Wiring it up for real: Devtools Account Statement PDF

Above is the happy path. The production checklist: The details below apply to Devtools Account Statement PDF.

**Account & key**

**Devtools Account Statement PDF:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Devtools Account Statement PDF: PDF**
- **Devtools Account Statement PDF:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.
