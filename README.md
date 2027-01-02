# CheeseSec Plugin Handbook

This handbook defines the plugin catalog, CRP package, signing, review,
release, and operations contracts used by CheeseWAF. It is maintained with
the same verification standard as code. An example is either executable or
explicitly marked as a contract example.

Authoritative runtime contract: `CheeseWAF/docs/architecture/crp-contract.md`.

## Current CRP v1 quick check

The current code parses only three archive entries: `manifest.json`, one regular
`artifact/<file>`, and `signatures/manifest.json`. It rejects unknown entries,
so `provenance/` and extension-specific fields cannot appear in a current v1
package.

The v1 manifest uses `api_version`, `kind`, `name`, `plugin_id`, `version`,
`namespace`, `publisher`, `source`, `source_root`, `release_sequence`,
`digests`, and `artifact`. See the minimal archive in
[`examples/crp-v1/`](examples/crp-v1/). Its Chinese and English instructions
are `README.md` and `README.en.md`; it carries two verifiable official ML-DSA-65 signatures but remains contract-only and cannot be installed by itself.
The mirrored publication schemas are in [`schema/crp-v1/`](schema/crp-v1/);
they validate shape, archive metadata, and offline signature/source-root trust against local roots and validity windows.

| Function | Domain |
|---|---|
| Catalog | `store.cheesesec.com` |
| OTA indexes | `ota.cheesesec.com` |
| Immutable resources | `res.cheesesec.com` |

Package classes are `official`, `enterprise`, `community`, `personal`,
`test`, and `development`. Each class has a separate namespace and source
root. A mirror, peer, OTA endpoint, or Ansible bundle cannot change that
identity.

Runtime installation, OTA, and CWEDP pull are not claimed until CheeseWAF's
stage board records executable evidence.

## ML-DSA-65 migration / 签名迁移

Use Python 3.12 and the pinned `cryptography` dependency from this repository's
requirements. The verifier and the publisher use pure ML-DSA-65, empty context.
The signed bytes are `cheesewaf-crp-signature-v1`, one LF and compact UTF-8 JSON
in the order `manifest`, `key_id`, `algorithm`, `signed_at`. Use the shared
serializer for manifest field order, escaping and UTC timestamps. The wire name
is `ml-dsa-65`. Encode raw public keys (1,952 bytes) and signatures (3,309 bytes)
as unwrapped standard Base64 (2,604 and 4,412 characters).

Provision fresh signing keys with new IDs. Verify the public keys out of band
before replacing local roots. Re-sign with an increased release sequence, keep
old publications immutable, and re-check offline before promotion. Signatures
are randomized: store the signed bytes to reproduce a specific archive. Never
use the example keys in production or mix legacy signatures into a quorum.
Record approvals, key IDs and digests for audit. Prepare a newly signed rollback
release in advance; do not lower the threshold or replay old packages.

升级前先分发并独立核对新公钥，使用新密钥 ID 和递增的发布序号重新签包。每条签名只含
`key_id`、`algorithm`、`value`、`signed_at`。公钥和签名都标注 `ml-dsa-65`，
旧签名不能混用，示例根不能用于生产。先离线验签，再由管理员确认并记录密钥 ID、签名集摘要
和审批结果。回退也要准备新签名的发布包，不覆盖旧附件、不降低阈值。

## Validation gate

The mirrored CRP v1 schemas are in `schema/crp-v1/`. The handbook CI validates
the schemas, every example manifest and signature set, artifact size/digests,
the exact three-entry archive layout, local Markdown links, and tracked-file
secret/release-artifact rules. Run the same checks locally:

```sh
python3 -m venv /tmp/cheesesec-plugin-docs-ci
/tmp/cheesesec-plugin-docs-ci/bin/pip install -r requirements-ci.txt
/tmp/cheesesec-plugin-docs-ci/bin/python scripts/check_workflow_policy.py
/tmp/cheesesec-plugin-docs-ci/bin/python scripts/validate_crp_v1.py
/tmp/cheesesec-plugin-docs-ci/bin/python scripts/secret_scan.py
git diff --check
```

The schema copy is kept byte-for-byte aligned with the publication repository's
canonical schema IDs. Validation dependencies and generated `.crp` files are
not runtime content and must not be committed.
Offline verification uses only the local trust-roots, source-registry, and
revocation inputs; no network request or signing key is accepted by the gate.

`package_id`, `class`, target API, platform/architecture, permissions, SBOMs,
and `provenance/` are v2 or extension planning. They need a new schema, parser,
and regression tests before they enter Get Started.

## DuckDB analysis extension

The planned DuckDB extension uses a host-provided asynchronous one-shot job. It reads
verified, redacted Parquet snapshots and emits only `analysis-record/v1`. It is not a
sidecar or arbitrary-SQL CLI, does not enter the WAF request path or state stores, and
denies network egress. CheeseWAF has not wired the job runtime or audit exporter; the
contract is not a claim that the extension is available.

See docs/duckdb-extension.md and docs/duckdb-extension.en.md. They define package layout,
offline/online delivery, signing-root rotation, compatibility gates, and audit restrictions.
They are not a claim that the extension is implemented or generally available.

## Notifier provider packs

The planned notifier provider pack contract (`crp.cheesewaf.io/notifier/v1`)
describes a delivery destination format for the core notifier. It is not a
sidecar, carries no executable, and gains no plugin network egress; its
`publication` block stays `planned` and non-installable. The schema and Feishu
example are mirrored in `schema/extensions-v1/` and `examples/extensions/`.
See docs/notification-plugins.md and docs/notification-plugins.en.md.

## Store and OTA contract mirror

The bilingual store and OTA contract in docs/store-ota.md mirrors the publication
repository's machine-readable policies and schemas. policy/, catalog/, and ota/
are intentionally fail-closed with empty live indexes. The six trust levels,
immutable release records, append-only withdrawals, offline CRP inputs, 34A
sidecar descriptor, fixed endpoint policy, and CWEDP pull-only boundary are
validated by scripts/validate_commercial_contracts.py.

Run the mirror gate locally:

    python3 -m venv /tmp/cheesesec-plugin-docs-ci
    /tmp/cheesesec-plugin-docs-ci/bin/pip install -r requirements-ci.txt
    /tmp/cheesesec-plugin-docs-ci/bin/python scripts/validate_commercial_contracts.py
