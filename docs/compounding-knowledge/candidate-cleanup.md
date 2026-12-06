# Candidate cleanup: Obsidian field notes to mindblank candidates

Issue: [#73](https://github.com/lancer1977/mindblank/issues/73). Parent: [Mindblank #23](https://github.com/lancer1977/mindblank/issues/23).

This turns private field notes in `~/vaults/polyhydra` into reviewed candidates for
mindblank. It never publishes anything. Candidates stay in the vault until a human
opts one in. Nothing in this process writes to `content/`.

## Hard rules

- Never set `mindblank: true` on a vault note. Only the human does that.
- Write only to `~/vaults/polyhydra/00_Inbox/mindblank-candidates/`. Scratch work goes
  to `/tmp/opencode/`, never `/tmp`.
- Never commit or push to `main`, never merge into `main`, never force-push.
  Branch from `dev`, open PRs into `dev`.
- Run a secret scan on staged changes before every commit. Treat any hit as a stop.
  Check for credential assignments, token and key strings, private key blocks, and private IP addresses.
- Never print a secret value. Report flags by kind and path only.
- Do not run `sync-from-vault.py` on candidates. Only human-opted-in notes sync.

## Steps

### (a) Inventory

Walk `01_Knowledge/` and `00_Inbox/` in the vault, skipping `00_Inbox/mindblank-candidates/` (our own drafts). Record each `.md` path, byte size,
and two flags:

- **Opted in**: frontmatter has `mindblank: true` (or `yes`). Exclude these. Ignore the
  legacy `publish: true` flag; it is not the opt-in.
- **Sensitive**: the path matches the sensitive list (regex hits, including false
  positives). Sensitive notes skip the automatic draft lane.

Write the inventory as JSON to `/tmp/opencode/mindblank-inventory.json`. Sensitive paths go
to a human review list at `/tmp/opencode/mindblank-sensitive-review.md`. That file is
paths only, with no note content, and stays outside the vault.

Expected counts at the time of writing: 310 candidates, 13 opted in, 28 sensitive.
If these numbers change, re-check before continuing.

### (b) Pick a batch

Choose 5 to 10 unflagged notes that are real how-tos or fixes (commands and steps that
solve a problem). Skip chat transcripts, link dumps, and notes that are only a title.
Record the chosen paths in the PR body.

### (c) Qwen draft

Call the local llama-server (`http://127.0.0.1:8090`, OpenAI-compatible
`/v1/chat/completions`) with:

- `model`: `/home/lancer1977/llm/models/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf`
- `chat_template_kwargs: {"enable_thinking": false}`. Without this, the reply goes to
  `reasoning_content` and `content` is empty.
- `max_tokens: 8192`, `temperature: 0.3`.

Ask for plain delimited lines (`TITLE`, `DESCRIPTION`, `TAGS`, `AREA`, `BODY`), not
JSON. Qwen's JSON broke on unescaped quotes in the body.

Qwen must:

- remove chatbot and meta text (for example "The original note recommends 0");
- keep commands and values exactly as written;
- keep each command in its own section (a verify step must not drift into a fix);
- replace real hosts, IPs, users, and paths with `<placeholder>`;
- add no facts that are not in the source.

Qwen picks `AREA`. The inventory's keyword category is only a guess.

Write `~/vaults/polyhydra/00_Inbox/mindblank-candidates/<slug>.md` with frontmatter keys
`title`, `description`, `tags`, `type`, `status: candidate`, `area`, `updated`. Do not write
`publish` or `mindblank` keys.

### (d) Haiku review gate

Run one Haiku review per candidate, with the source note and the candidate attached.
Use `opencode run -m anthropic/claude-haiku-5-5` with the attachments, and ask for a JSON
object only. The reviewer uses no tools and edits nothing.

Verdict schema: `{"verdict": "pass" | "revise" | "drop", "score": 0-100, "reasons": [...]}`.

The reviewer checks:

1. secret or private-host leak (fail if found);
2. factual drift against the source;
3. command changes, including a verify step moved into a fix section;
4. usefulness.

Revision cap: one Qwen revision round per `revise` verdict, using the reviewer reasons
as input, then one re-review. A candidate still at `revise` after that goes to the
operator. Do not hand-edit it to pass. A `drop` verdict is final.

Write all verdicts to `/tmp/opencode/mindblank-verdicts.json`, keyed by file name.

### (e) Ranked summary for the operator

List candidates by verdict (`pass`, then `revise`, then `drop`), then by score. For each
one give: path, verdict, score, one-line reason. Add a line for any source-note error the
review found (for example, a wrong claim in the original), because the source needs fixing
in the vault, not in the candidate.

### (f) Human opt-in, then sync and build

The human reviews the ranked list and, for each approved candidate, copies the note into
the normal vault location and adds `mindblank: true` by hand. Then, per the repo README:

1. `python3 -I scripts/sync-from-vault.py --dry-run`, then the real run.
2. Review `git diff -- content/`.
3. `python3 -I -m unittest discover -s tests`, `npm run check`, `npx quartz build`.
4. Commit on `dev`. Publishing from `main` is a separate human step.

## Known failure modes

- Meta text leaks into the draft ("The original note recommends 0"). The reviewer must
  check for it; the draft must remove it.
- Verify commands drift into the fix section.
- Tags carry over verbatim (`status/active`, `work/unsorted`). Qwen should output clean
  technical tags only.
- The source note itself can be wrong. The review may flag a candidate as drift when the
  candidate is the correct one. Route that to the operator as a source correction.
- Loopback addresses in config (for example `127.0.0.1:5000`) are not private hosts, but
  the reviewer should still confirm they are generic and in the source.
