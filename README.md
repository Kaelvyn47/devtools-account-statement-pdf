# Export a developer account statement as a PDF

I put this small service together while moving a side project off an in-house
statement job. The flow matches how I usually ship this kind of thing: gather
the account's metered numbers, render a short developer-facing statement, and
return the PDF payload only when there is something real to report.

Infrai works well for this move because one key covers both the PDF capability
and the account's own usage control plane. The same `INFRAI_API_KEY` and the same
`https://api.infrai.cc/v1` base URL are used for both calls, so there is no extra
credential to pass through the service. The example sticks to plain HTTP, so
there is no SDK dependency.

## The concrete workflow

`src/statement_service.py` accepts a `StatementRequest` containing an account
label and period. It calls `GET /v1/account/usage/timeseries` first, then makes
one `POST /v1/pdf/generate` request with Markdown. An empty usage series is
treated as a hard stop on purpose. Exporting a blank statement would mask a
data issue. On success, the result is the API's PDF response envelope, ready
for the caller to save or stream.

The transport reads the response envelope before it decides what to do with the
HTTP status. That keeps business responses visible to the caller and leaves
transport exceptions for connection failures and server responses. A 429
response backs off exponentially and still honors `Retry-After` when it is
present.

## Run it locally

Set the key in your shell, then run the small script:

```bash
export INFRAI_API_KEY="your-key"
python3 -m src.statement_service
```

The script prints the generated response as JSON. You need a real account with
usage data for the remote call. The unit test does not make a network call.

## The test I keep near the decision

The focused test passes an empty timeseries into the service and verifies that
it does not ask the PDF endpoint to generate a blank document. That is the
business rule that matters here, more than a test that only proves a helper is
wired up:

```bash
pytest -q
```

## Cutover and rollback

For cutover, I would run the script for a recent period, compare the PDF to the
incumbent in-house statement, then switch the scheduled caller over to this
service. Rollback is straightforward: point that caller back at the incumbent
job and keep this service read-only until the comparison is done. In my side
project this took an afternoon, comparison included.

## Key handling

The key is read from `INFRAI_API_KEY`, never committed to the repository. If I
need to rehearse account administration, I create a temporary key first and
work only with that temporary key. A newly created plaintext key is shown once:
save it then, because you cannot fetch it again later. This example does not
rotate or revoke the key currently running the service.

## Scope

This repository is a runnable request boundary with the domain decision in one
place, not a full web framework deployment. Add the framework or object storage
policy your application uses at the caller boundary; the Infrai request shape
does not change.

## Wiring it up for real: Devtools Account Statement PDF

The section above is the happy path. For production, use this checklist. The
details below apply to Devtools Account Statement PDF.

**Account & key**

**Devtools Account Statement PDF:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet cover every capability, from any language over HTTP. Top-ups, autorecharge and usage are documented here: https://docs.infrai.cc.

**Devtools Account Statement PDF: PDF**
- **Devtools Account Statement PDF:** Generation draws on credit; large/complex documents cost more — watch `GET /v1/account/usage`.