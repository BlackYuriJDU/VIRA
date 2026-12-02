# Operational alerting runbook

`GET /api/v1/ops/alerts` returns alerts with a `runbook_url` pointing at
the matching section below. Alerts are read-only snapshots; fix the condition and
refresh.

## outbox_dead_letter {#outbox_dead_letter}

Events exhausted their retry budget. Inspect
`GET /api/v1/admin/jobs` and the dead-letter rows, fix the consumer or payload,
then requeue or discard deliberately. Do not delete evidence before recording the
cause.

## outbox_pending {#outbox_pending}

More than 1000 events are waiting for publication. Check the worker is running,
the job queue is draining, and the database is not locked. Scale workers only
after confirming the bottleneck.

## jobs_dead {#jobs_dead}

Dead jobs exhausted `max_attempts`. Inspect `last_error`, fix the handler, then
retry the job from the admin API.

## jobs_pending {#jobs_pending}

The queue is backing up. Check worker health, database latency and scheduled
maintenance windows. A sustained backlog usually means one slow job kind.

## jobs_failed {#jobs_failed}

Failed jobs are retryable but not moving. Inspect the newest errors, fix the
cause, and let the worker retry or requeue manually.

## devices_stale {#devices_stale}

Active devices have never sent a heartbeat. Check pairing, network reachability,
reverse-proxy/access-provider configuration and device credential validity.

## credentials_expired {#credentials_expired}

At least one device credential has expired. Re-enroll or rotate the device from
the dashboard. Expired credentials cannot ingest events.

## credentials_expiring {#credentials_expiring}

Credentials expire within seven days. Rotate them during a quiet period and keep
the old credential until the client confirms the new one.

## agent_failures_24h {#agent_failures_24h}

Three or more agent runs failed in 24 hours. Inspect the run timeline
(`GET /api/v1/runs/{id}/timeline`), the model/provider health and tool errors.
Retry only after the underlying failure is understood.

## ingest_anomalies {#ingest_anomalies}

A device has repeated ingest errors or a large queue backlog. Check the client
outbox, consent state, event schema version and server rate limits.

## disk_pressure {#disk_pressure}

Disk usage is above 85% (warning) or 95% (error). Free space, rotate logs and
verify backups are not filling the volume. Do not delete the master key or the
active database.

## database_size {#database_size}

The SQLite database is above 1 GB (warning) or 5 GB (error). Check retention,
event volume and rollup jobs. Back up before any manual compaction or archive.

## How alerts reach operators

The admin dashboard/API is the source of truth. External delivery can be added
through the notification webhook or a monitoring scrape of this endpoint; the
repository does not run a hosted pager.
