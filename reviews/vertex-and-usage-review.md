# Vertex and daily usage review

**Scoped implementation gates: PASS. Runtime deployment acceptance: pending.**
Runtime follow-up on 2 November: boot/container isolation, keyless ingestion and
app health passed on commit `5ff0d8e`; see [runtime proof](vertex-runtime-proof.json).
Generation is still unaccepted: two recorded requests failed before tools, and
the third was interrupted. All three remain counted. CLI reauthentication is
required before the next diagnostic case. The source review below is preserved
with its original pre-deployment status.

Reviewed against the approved GCP deployment and the owner's final hard limit:
50 real AI chat attempts per Los Angeles day across the whole app, including
two 25-case trials. There is no evaluation exemption in the running app.

Base commit: `486f4cf`. Frozen source SHA-256:
`5955736171998cb1e1af5177e83768fc40e688e137bd3cd9e5378ecd4c2ba555`.
Runtime, tests and configuration matched the frozen manifest before these
review artifacts were added. This is an increment over the earlier review.

## Result and corrections

Both selected models succeeded through Vertex using an operator's short-lived
credential: `gemini-embedding-001`, 768 dimensions in `us-central1`, and
`gemini-3.6-flash` in `global`. This resolved the earlier Developer API prepaid
wallet blocker. VM identity and production workloads still need live acceptance.

The implementation uses native ADC, an explicit model/quota project, and a
keyless service account with only prediction and service-consumption permissions
on the Druim-billed API project. No API key is mounted. Only app/ingest share the
model egress bridge; edge has separate egress and an internal proxy network.

PostgreSQL reserves a daily message atomically before any model/MCP work. A
failed attempt retains its reservation. Storage failure prevents AI work. The
50 CHECK and update predicate protect concurrent requests; Los Angeles calendar
dates determine midnight, independently of browser and database session timezone.

Review found that synchronous credential startup could block an async deadline.
Both async client-creation paths now run off the event loop. Blocking-factory
regressions pass on corrected code and fail on the broken snapshot before any
RPC can start. Tests also now cover absent project configuration, doubled query
embeddings, fixed winter/summer midnight boundaries and parsed systemd settings.

An observed host principal, systemd-resolve UID991, could reach metadata HTTP
while unable to read the root-only DB secret. The host guard preserves that
credential boundary: only root can use host metadata HTTP/HTTPS. Forwarded
containers may use identity only from `br-quantic-ai`; DNS53 remains available
to other bridges. Unrelated host DNS, DHCP and time traffic is preserved.

The early-boot unit starts before networking, resolved and Docker, which require
a successful guard. This closes the host-service startup window as well as
container startup. The owned rules replace atomically and preserve other rules.

## Evidence

- Full ordinary gate: **84 tests passed**, including real PostgreSQL, 51 concurrent
  reservations allowing exactly 50, date rollover, real MCP stdio and installed
  SDK constructor checks. Compose/port/secret checks, JS and shell syntax passed.
- The frozen firewall script passed real IPv4/IPv6 syntax and idempotence checks
  inside an isolated VM network namespace. Its SHA-256 is
  `5c6d07237eacc01b2c73fdd505d99d00aa5e03e91436060c4311d368570fe37a`.
  This check changed no host firewall rules.
- Corrected scoped mutation boundaries reached 100% for the bounded generated/
  directed sets: Vertex configuration, ADC/MCP settings, embedding requests,
  daily gate, reservation/SQL, packet rules, startup deadlines and unit lifecycle.
  See the JSON proof and score files beside this report.
- Seven unchanged SDK-constructor context survivors are disclosed separately in
  the QA proof. They are outside the newly changed critical boundaries; no
  exhaustive mutation or perfect-bug-detection claim is made.
- Independent inverse review retained no source defect. The 20-schema upgrade
  concern was withdrawn: that candidate was never committed/deployed. Direct VM
  SQL returned no daily usage table; only disposable review databases saw it.
- No Allowly repository, public SDK, receipt or cross-repository contract changed;
  the Allowly contract-linter consumer lane is not applicable.

## Remaining runtime checks

Before identity attachment, verify the installed native unit graph and denied
nonroot/container metadata access. After attachment/reboot, verify ordering,
root/model identity access, denied other consumers, DNS, Vertex ingestion and app
health. Then run the two metered 25-case trials and record their actual quality,
served model and latency. Public DNS/Access/HTTPS remain the agreed user handoff.
The earlier source review remains historical; it does not describe current
Vertex billing or the owner's final 50/day allowance.
