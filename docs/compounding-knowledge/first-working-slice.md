# The First Working Slice: one small contract, proven end to end

DRAFT — educational text, not canonical policy and not approved for public release. Not in `content/`; promotion needs editorial review and the existing `mindblank: true` opt-in. Tracking: mindblank#66, part of the F³ / MFD public foundations work (lancer1977/mapped-frontier-development#254, mindblank#31).

Functional Foundation First (F³) says to build something small that works, show that it can be trusted, and compose from there. The hard part is the first step: what is the smallest piece that is still real? This guide walks through one real slice from a private project, HydraTerm, and labels each claim by how well it is established.

## What a first working slice is

A first working slice is the smallest increment that has all four of these, tied together:

1. A narrow contract: a small, named behavior with stated limits.
2. Automated tests that fail when the contract is broken.
3. A reference consumer: real code that uses the contract, so it is not infrastructure waiting for a user.
4. Evidence: output you can point to, labelled by what it proves.

It is not a prototype, and it is not a product. It is the first piece you can safely build on.

## The example: a deterministic attention queue

HydraTerm is a keyboard-first attention queue and review surface for sessions. At the time of this slice it ran only on deterministic fixtures: it had no live adapter, no listener and no persistence. The slice below made one question answerable: given a set of sessions, which one is first, and why?

The repository is private, so the identifiers below are citations, not links. They are real; a reader without access cannot check them, which limits how far this guide can be audited from outside. All four merged into `main` on 2026-07-29.

| Part                | Issue | PR  | Merge commit |
| ------------------- | ----- | --- | ------------ |
| Contract and tests  | #32   | #36 | `b1d7225`    |
| Contract versioning | #35   | #39 | `9c797ba`    |
| Reference consumer  | #18   | #25 | `66a8ad1`    |
| Browser evidence    | #24   | #40 | `399dfa7`    |

### 1. The narrow contract (issue #32, PR #36)

The issue stated seven acceptance criteria and, just as important, a boundary: no action dispatch, journal, persistence, listener or live adapter. Later work owned those, and the issue named which issues owned them.

The contract, as merged:

- A session identity is the tuple host, owner, backend and session id, with a stable string key built from it.
- Ranking is a pure function. It does not change its input and returns every session with a rank and the reason it was placed after the one before it.
- The order is state priority, then most recent update, then identity. The reason recorded is whichever of those three decided the placement.
- Packet freshness is an explicit state, with a fixed clock and a stated clock-skew allowance. A malformed date or negative limit counts as stale.
- A stale or superseded packet, or a missing capability, does not authorize an action affordance in the read model.

Notice what is missing. The contract has no UI and no network, which keeps it small enough to test completely.

### 2. The tests (PR #36)

The same PR added a `read-model contracts` test group of three tests, and extended the fixture tests:

- ranking shuffled input gives the expected order, leaves the source array unchanged, and records tie reasons;
- offset timestamps rank by instant, not by text;
- identity keys differ when the owner differs, and the clock-skew boundaries behave as stated.

The second test exists because of a review finding. The PR reports that an independent read-only review found and blocked a P1 defect: offset timestamps were being ordered as text. The fix came with a regression test. That is the F³ habit in miniature: the bug became a test, not a note.

### 3. The versioning follow-up (issue #35, PR #39)

Reviewing #32 raised a P2 question: the fixture format had changed shape, and nothing said what its version number meant. A separate issue, not a rider on the contract PR, defined the version as that of the whole fixture bundle (now 2), made the code accept only the current version, and documented the fail-closed rule: no migration, no negotiation, no silent coercion. The tests cover the supported form and the rejected legacy, future and unknown-field forms.

### 4. The reference consumer (issue #18, PR #25)

A contract with no consumer is a guess. HydraTerm's visual shell already existed, and an earlier review of it had flagged that the first review target came from the fixture's array order rather than from the ranking. PR #25 made the UI choose its initial selection from rank 1 of the same ranked, filtered list it renders, and keep an explicit user selection while it stays visible. Its regression tests use shuffled source order and offset timestamps, so a wrong implementation cannot pass by accident.

### 5. The evidence (issue #24, PR #40)

Unit tests show the function is right. They do not show the screen is. PR #40 added a deterministic shuffled fixture mode and a browser proof asserting that the initially selected card is visible rank 1, that its packet belongs to the same session, that a pointer selection survives a filter update, and that focus stays on the element the user controls.

## How well is each claim established?

F³ keeps four states apart: reported (someone said so), implemented (the code exists), verified (checked against stated acceptance with evidence) and operationally proven (observed in the running system through the real journey). Merging does not move a claim between them.

| Claim                                                                                                    | State             | Basis                                                                          |
| -------------------------------------------------------------------------------------------------------- | ----------------- | ------------------------------------------------------------------------------ |
| The contract, tests and consumer code exist on `main` at `399dfa7`                                       | Implemented       | merged PRs #36, #39, #25, #40                                                  |
| Clean install and the repository's single validation command pass at `399dfa7`, including 21 of 21 tests | Verified, fixture | re-run for this guide on 2026-12-05: `npm ci` then `npm run validate` exited 0 |
| Validation passed at each PR's own head (17, 18, 20 and 21 tests across the four PRs)                    | Reported          | PR descriptions; not re-run per head                                           |
| An independent review found no P0 to P3 findings on each final head                                      | Reported          | PR descriptions; review text not inspected                                     |
| Browser proof passes and accessibility scan has no serious or critical violations                        | Reported          | PR #40 description; the browser proof was not re-run for this guide            |
| The queue works for real agent sessions                                                                  | Not shown         | no live adapter existed                                                        |

Two lessons sit in that table. First, the verified row is labelled fixture: every input is seeded data, and F³ asks that fixture evidence never be reported as live. Second, the browser proof is a reported result here, because re-running it needs a browser setup that this guide did not use. A guide that quietly promoted it to verified would break the rule it teaches.

## What this slice does not show

- It is a Minimum Viable Foundation for one capability, not a product. Nothing here proves a user gets value.
- Recovery and observability are not applicable at this scope: the code is pure and has no process, state or network. Say so rather than inventing a pass.
- Whether the contract holds against live data is unknown, and an unknown is not a pass.
- A single day's delivery, all merged on one date, is not a general rate. Do not read a cadence into it.

## Try it on your own project

1. Pick one question your software must answer reliably, and write it as a contract of a few lines.
2. Write down what the slice will not do, and which issue owns each excluded thing.
3. Write tests that fail if the contract is broken, including shuffled or hostile inputs. Turn each review finding into a test.
4. Connect one real consumer in the same run of work. If none exists, the slice is too early or too wide.
5. Collect evidence and label each item fixture or live, and reported, implemented, verified or operationally proven.
6. Follow up on gaps as separate issues, such as versioning and browser proof here, instead of widening the first PR.

## Canonical references

- Functional Foundation First (F³), published Mindblank article, and its MFD doctrine document (`docs/mfd/functional-foundation-first.md` in the Mapped Frontier Development repository), epic #254. Verify that repository's visibility before linking publicly.
- Mapped Frontier Development, published Mindblank article.

## Revision history

- 2026-12-05: first draft (mindblank#66). Example facts taken from the HydraTerm issue and PR records listed above and a local clean re-run at `399dfa7`.
