# Mindblank: durable context

Last updated: 2026-12-08. Keep this file current so the discussion does not
restart from zero. Each session appends to "Decisions" and "Open" rather than
rewriting history.

## What this covers

The `mindblank` repo: the Quartz site, `scripts/sync-from-vault.py` (the
opt-in vault sync with its credential guard), `scripts/build_manifest.py` and
the committed knowledge manifest, the `runbook/` .NET app, tests, and the
compounding-knowledge drafts under `docs/compounding-knowledge/`. Drafts there
are not public content; approved articles enter through the vault opt-in
workflow, never directly into generated `content/`.

## Repos

| Repo           | Where                                   | Role                                                         |
| -------------- | --------------------------------------- | ------------------------------------------------------------ |
| mindblank      | https://github.com/lancer1977/mindblank | The public site and sync tooling.                            |
| Obsidian vault | `~/vaults/polyhydra` (outside Git)      | Source of notes. Only `mindblank: true` notes are published. |

## Decisions

- Explicit opt-in is `mindblank: true`; the vault's older `publish: true` flag is
  not the opt-in, because 800+ legacy notes carry it and some hold credentials
  (README).
- A sync that selects zero notes refuses to prune a populated `content/` unless
  `--allow-empty` is passed (README).
- 2026-11-28: the compounding-knowledge epic
  ([#23](https://github.com/lancer1977/mindblank/issues/23)) was filed with
  stages M0 to M7 tracked as issues; the roadmap (added 2026-12-02) says native
  milestone objects are not created.
- 2026-12-03: CI also runs on push to `dev` (PR
  [#60](https://github.com/lancer1977/mindblank/pull/60)).
- 2026-12-06: candidate drafts are excluded from the manifest inventory step (PR
  [#75](https://github.com/lancer1977/mindblank/pull/75), issue #73).

## Open

- The roadmap says Dev Forge is archived and the policy successor needs
  confirming, while other pages in `docs/compounding-knowledge/` still say Dev
  Forge owns policy.
- The roadmap says the AAH repo was inaccessible through the connector when it
  was written, so M6 stays tracked here until verified.
- M7 case studies require publication approval before anything is published.
