# YouTube Episode 1: F³ and MFD (recording prep)

DRAFT: recording prep for the owner, not canonical policy and not published content. Not in `content/`; this file has no `publish:` or `mindblank:` frontmatter on purpose. Tracking: mindblank#62, part of the F³ / MFD public foundations work (mindblank#31). Recording and publishing are owner actions; nothing here posts anything.

Sources, all public or already drafted here: the live articles [Functional Foundation First](https://notes.polyhydra.app/engineering/Functional-Foundation-First) and [Mapped Frontier Development](https://notes.polyhydra.app/engineering/Mapped-Frontier-Development), the First Working Slice guide (now in `content/engineering/`; its live URL returned 404 when this prep was written, so confirm it is deployed before linking it on screen or in the description) and the [F³ vs. Agile draft](f3-vs-agile-devto-draft.md). Where the script states a fact, it comes from one of those. Re-read the live articles before recording in case they changed.

## Working titles (pick one)

1. **Build the Foundation First: F³ and MFD in 12 Minutes**
2. **What Does "Working Software" Actually Prove? F³ Explained**
3. **Foundation, Not Infrastructure: A Small Slice That Earned Trust**

Recommended: option 2. It poses a question, and the question is the thesis of the episode.

## Hook (one line)

"A merged pull request is not proof that your software works, so what is?"

## Target length

10 to 15 minutes. The timings below add up to about 14 minutes at a steady spoken pace (roughly 150 words per minute). The spoken script is about 2,100 words, excluding cues; at a slower pace it runs near 15 minutes, so trim the Agile or MFD segment first if you run long.

## Segment outline

| Time          | Segment                    | Purpose                                                                   |
| ------------- | -------------------------- | ------------------------------------------------------------------------- |
| 0:00 - 0:45   | Cold open                  | Pose the question; promise the payoff.                                    |
| 0:45 - 3:00   | What F³ is                 | The one-line philosophy, the two warnings, the five principles.           |
| 3:00 - 4:45   | MVF vs MVP                 | Two different questions; what an MVF contains.                            |
| 4:45 - 6:30   | Maturity levels            | The six levels, per capability, not a waterfall.                          |
| 6:30 - 10:00  | HydraTerm first-slice walk | One real small slice: contract, tests, consumer, evidence, honest labels. |
| 10:00 - 11:15 | F³ vs Agile in one minute  | Not a rival; an extra question about early increments.                    |
| 11:15 - 13:00 | How MFD maps it            | The map, the delivery loop, evidence as deliverable.                      |
| 13:00 - 14:00 | Call to action             | Read the two Mindblank articles; try the exercise.                        |

## Narration script

Cue key: `[SCREEN: ...]` is what to show. Stage notes in _italics_ are for you and are not spoken. Speak naturally; the words are a guide, not a teleprompter.

### Cold open (0:00 - 0:45)

[SCREEN: Title card with the episode title; then a terminal or GitHub view of a merged pull request with a green check.]

Here is a green check mark. The pull request merged. The agent said it was done. So, does the software work?

Honestly, you do not know yet. "Merged" tells you the code is in. It does not tell you the thing behaves the way anyone needs it to, with real data, when something goes wrong.

[SCREEN: Text overlay: "reported / implemented / verified / operationally proven".]

In this episode I want to give you a small vocabulary for that gap, a way of ordering your work so the gap shows up early, and one real, small example. The philosophy is called Functional Foundation First, or F³. The method that goes with it is called Mapped Frontier Development, or MFD. Both are written up on my Mindblank notes site, and I will link them below.

### What F³ is (0:45 - 3:00)

[SCREEN: The Functional Foundation First article, scrolled to the top. Highlight the quote.]

Let me start with the whole idea in one sentence. It is a quote from the article:

"Build foundations that earn our trust, primitives that invite experimentation, and products that emerge from their composition."

[SCREEN: Highlight "build something small that works, establish that it can be trusted, and then compose it into something bigger."]

Said more plainly: build something small that works. Establish that it can be trusted. Then compose it into something bigger.

There are two warnings packed into that, and I think both matter.

[SCREEN: Two-column graphic. Left: "A beautiful interface cannot compensate for an unreliable foundation." Right: "A foundation with no real consumer is not much of a foundation."]

First: a beautiful interface cannot make up for an unreliable foundation. If the thing underneath is shaky, polish just hides it for a while.

Second, and people forget this half: a foundation that never serves a real consumer is not much of a foundation. F³ is not "build infrastructure for six months and hope". The goal, in the article's words, is functional proof, not infrastructure for its own sake.

[SCREEN: The five principles as a list, appearing one at a time.]

The article boils the attitude down to five principles.

Observable before autonomous. Before something runs on its own, you can see what it is doing.

Recoverable before scalable. It can fail and come back safely before you make it bigger.

Composable before comprehensive. Small pieces that fit together beat one giant thing that does everything.

Dogfood before polish. Use it yourself first.

And evidence before completion. You do not get to say "done" until you can show something.

One more point from the article that I like: a raw command-line tool, an API, a terminal interface or a simple web page can be an excellent proof. You do not need a finished product to prove a capability.

### MVF vs MVP (3:00 - 4:45)

[SCREEN: Split screen with two labels: "MVP" and "MVF".]

You have probably heard of the Minimum Viable Product, the MVP. F³ adds a sibling: the Minimum Viable Foundation, the MVF.

The difference is the question each one answers. An MVP asks: does a user find value in this? An MVF asks: is the underlying capability dependable? Both questions matter. They are just different questions, and a lot of projects only ever ask the first.

[SCREEN: Checklist graphic with five items, revealed one by one.]

According to the article, an MVF should have a bounded contract, which means a small, named behavior with stated limits. Repeatable tests. Observable behavior. A safe recovery path. And a functioning consumer, appropriate to the risk.

Notice the last words: "appropriate to its risk". A throwaway script does not need the same bar as something people depend on. The article says to use requirements proportionate to risk, and that is a judgment call that stays with you.

Notice also what an MVF does not need: a finished product interface.

[SCREEN: The "practical example" section of the article.]

The article gives a made-up example, and it says plainly that it is illustrative, not a deployed system. Imagine a coding automation service. Instead of starting with a fleet dashboard, first prove that one worker can claim a task, build and test an isolated change, report failure accurately, and recover without duplicating work. Then a dashboard becomes useful, because it has real execution data to display.

### Maturity levels (4:45 - 6:30)

[SCREEN: The six-step maturity list from the article, as a staircase graphic.]

F³ also proposes a maturity progression. Six levels.

One, exploration: test a hypothesis in a bounded experiment.

Two, MVF: show a dependable contract and a working reference consumer.

Three, functional primitives: independently testable, composable capabilities.

Four, proof of composition: a real workflow using those capabilities together.

Five, product experience: check usability, accessibility and quality.

Six, continuous evolution: keep improving through real usage and feedback.

[SCREEN: Overlay text: "per capability, not a waterfall".]

Now, the important caveat, which the article states directly: these are per-capability maturity distinctions, not mandatory waterfall stages. One part of your system can be at level two while another is still exploration. Experiments can run alongside stable work.

And I want to be honest about the status. The article calls itself an owner-endorsed philosophy, and says the maturity progression and the MVF standard are evolving proposals. It is not a released specification, and it is not a claim that everyone uses it. Treat it as a way of thinking you can try, not a rulebook.

### The HydraTerm first-slice walkthrough (6:30 - 10:00)

[SCREEN: Title card "A real first slice". Project name only: HydraTerm.]

Theory is cheap, so here is a real, small example from one of my own projects, called HydraTerm. It is a keyboard-first attention queue and review surface for sessions. At the time of this slice it ran only on fixed test data: no live connection, no persistence. That is deliberate. It is a first slice.

The question this slice made answerable was: given a set of sessions, which one comes first, and why?

[SCREEN: Four-part graphic: Contract, Tests, Consumer, Evidence.]

The first-working-slice guide says a first working slice has four things tied together. A narrow contract. Automated tests that fail if the contract breaks. A reference consumer, meaning real code that uses the contract. And evidence you can point to, labeled by what it actually proves.

It is not a prototype and it is not a product. It is the first piece you can safely build on.

[SCREEN: The contract bullets from the guide, one at a time.]

Part one, the contract. The work stated a boundary as well as a goal: no action dispatch, no persistence, no listener, no live connection. Other work owned those, and it said which. Inside that boundary, the contract was small. A session has an identity built from host, owner, backend and session id. Ranking is a pure function: it does not change its input, and it returns every session with a rank and the reason it landed where it did. The order is state priority, then most recent update, then identity. And a stale packet, or a missing capability, does not allow an action to appear in the read model.

Notice what is missing: no user interface and no network. That is what keeps it small enough to test completely.

[SCREEN: Test names or a short test-run output; keep it generic.]

Part two, the tests. They cover shuffled input giving the expected order, the original array left unchanged, and the tie reasons being recorded. One test exists because of a review finding: an independent review found that timestamps with different offsets were being ordered as text instead of as moments in time. The fix came with a regression test. I love this as a habit. The bug became a test, not a note.

Part three, a follow-up, kept separate on purpose. Reviewing the first piece raised a question: the fixture format had changed shape, and nothing said what its version number meant. That became its own small piece of work: the version covers the whole fixture bundle, the code accepts only the current version, and anything else is rejected rather than quietly coerced. Not a rider on the first change. A separate, small, finished thing.

[SCREEN: Show the UI idea in words only if you have a safe screenshot; otherwise a diagram of "ranked list -> first selection".]

Part four, the reference consumer. A contract with no consumer is a guess. The visual shell already existed, and an earlier review had noticed that the first thing it selected came from the order of the test data, not from the ranking. The fix made the interface choose its first selection from rank one of the same ranked list it displays, and keep what the user picked while it stays visible. Its tests use shuffled order and mixed offsets, so a wrong version cannot pass by accident.

Part five, the evidence. Unit tests show the function is right. They do not show the screen is. So a browser check was added with shuffled test data, asserting that the first selected card really is rank one and that a user's selection survives a filter update.

[SCREEN: The claims table from the guide: Implemented, Verified (fixture), Reported, Not shown.]

Now the part I care about most: how well established is each claim? F³ keeps four states apart. Reported: someone said so. Implemented: the code exists. Verified: checked against stated acceptance, with evidence. Operationally proven: observed in the running system, through the real journey.

In the guide, the code being merged is implemented. When I re-ran a clean install and the project's single validation command, it passed, all 21 tests, and I labeled that verified, but on fixture data. The browser proof and the review results I labeled reported, because I did not re-run them for the guide. And "the queue works for real agent sessions" I labeled not shown, because there was no live connection yet.

[SCREEN: Highlight the label "Verified, fixture" and "Not shown".]

That honesty is the point. A fixture result is not a live result, and an unknown is not a pass. And this slice is a minimum viable foundation for one capability, not a product. It does not show anyone gets value from it.

### F³ vs Agile in one minute (10:00 - 11:15)

[SCREEN: Two-circle graphic: "Agile: how we organize work" and "F³: what early increments should prove", overlapping.]

Quick aside, because someone always asks: is this anti-Agile? No. They are not competing on the same axis.

Agile is mostly about how you organize work and respond to change. F³ is about what your first usable increments should prove. They agree on small usable increments, on not building speculative infrastructure, on learning from real usage, and on welcoming change.

[SCREEN: Text: "What has this actually proven, and with what kind of evidence?"]

Where F³ adds something is one extra question to ask of each early increment, on top of "does a user see value?": what has this actually proven, and with what kind of evidence? If your team already has a crisp definition of done and a habit of live verification, F³ may mostly give you vocabulary. And again, it is young. I am not claiming it beats anything. There is no study behind it. It is an argument and a tool.

_Optional pointer: "I wrote a longer comparison, linked in the description." Only say that if the Dev.to post is actually published by the time you upload._

### How MFD maps it (11:15 - 13:00)

[SCREEN: The Mapped Frontier Development article, top.]

So F³ is about priorities: what to prove first. Mapped Frontier Development, MFD, is the method that makes the plan explicit.

In the article's words, MFD is a method for making the intended product boundary explicit before material implementation, and reconciling delivered work against that boundary. It gives humans and coding agents a shared map: what we are building, why it matters, what is authorized, and how we will know it works.

And the article says the map should evolve with the product. It is meant to reduce ambiguity and repeated decisions, not to turn every small change into paperwork.

[SCREEN: The six-step delivery loop, as a cycle graphic.]

The delivery loop has six steps. Discover the current state and define the outcome. Map scope, constraints, dependencies, non-goals and open decisions. Set acceptance criteria, a verification strategy and the right authorization. Divide the work into slices that are each useful and testable. Implement, review and integrate within those boundaries. Then reconcile what you built against the map, record evidence, and update what you know.

Use a light version for low-risk changes and fuller discovery for material product, architecture, data, security or operational changes.

[SCREEN: Highlight "Evidence is part of the deliverable" and the four verification layers.]

Two ideas connect straight back to the slice we just walked through. First, evidence is part of the deliverable. For each feature you identify the verification layers that apply: unit tests, integration or contract tests, end-to-end or consumer proof, and live smoke checks where they make sense. If a layer does not apply, you record why, who made that judgment, and what replaces it. Screenshots and demos can complement behavioral proof but do not automatically replace it.

Second, keep implemented, verified and shipped distinct. An internal integration result is not evidence of a public release.

[SCREEN: Highlight "Delegating implementation does not delegate unlimited authority."]

And one line that matters a lot when coding agents are involved: delegating implementation does not delegate unlimited authority. Approval for one change does not authorize deployment or unrelated changes.

[SCREEN: Highlight "How F³ fits".]

The fit, then: MFD supplies the shared map, the acceptance boundaries and the evidence. F³ guides the order in which value is established. Like F³, the article describes itself as an introductory explanation of an evolving methodology. It is not a complete specification.

### Call to action (13:00 - 14:00)

[SCREEN: Both article titles with URLs; then the description links; then an end card.]

If you take one thing from this episode, make it an exercise. Pick one capability on your current backlog. Write down what you can honestly claim about it today: reported, implemented, verified, or operationally proven. Label its evidence as fixture or live. Then decide whether your next piece of work should move that state forward before you add more surface area.

If that tells you nothing new, your process is already doing the job, and you can ignore all of this with a clear conscience. If it surprises you, that is the useful part.

The two articles, Functional Foundation First and Mapped Frontier Development, are on Mindblank, my notes site. The links are in the description. Read them, tell me where they are unclear or wrong, and I will fix them. Thanks for watching.

## Description block

Paste into the YouTube description. Adjust timestamps to match the final cut. Chapters must start at 0:00 and each be at least 10 seconds long.

```text
What does "working software" actually prove? A short tour of Functional Foundation First (F³) and Mapped Frontier Development (MFD): build something small that works, show it can be trusted, then compose from there. Includes a real first-slice walkthrough from a project called HydraTerm and an honest look at how claims are labeled (reported, implemented, verified, operationally proven).

Read the articles:
- Functional Foundation First (F³): https://notes.polyhydra.app/engineering/Functional-Foundation-First
- Mapped Frontier Development (MFD): https://notes.polyhydra.app/engineering/Mapped-Frontier-Development

Status note: F³ and MFD are evolving proposals and methods, not released specifications and not a claim of universal adoption.

Chapters:
0:00 Cold open
0:45 What F³ is
3:00 MVF vs MVP
4:45 Maturity levels
6:30 HydraTerm first-slice walkthrough
10:00 F³ vs Agile in one minute
11:15 How MFD maps it
13:00 Read the articles

Tags: functional foundation first, F3, mapped frontier development, MFD, minimum viable foundation, MVF, MVP, software engineering, agile, software testing, ai coding agents, engineering philosophy, evidence-based engineering
```

## Pre-record checklist

- [ ] Re-open both live articles and compare to the script; update any quote that changed. Both URLs returned HTTP 200 when this prep was written.
- [ ] Decide the title (recommended: option 2) and make the thumbnail text match it.
- [ ] Prepare the on-screen assets: the two articles (zoomed so text is readable), the four-state labels graphic, the contract/tests/consumer/evidence graphic, the maturity staircase, the claims table from the first-working-slice guide.
- [ ] HydraTerm: show only the project name and generic graphics. No private repository pages, issue or PR numbers, hostnames or internal URLs on screen. If you show a terminal or test output, check the window title, prompt and history first.
- [ ] Do not read out or show private identifiers (commit hashes or issue numbers from the private project). The script avoids them on purpose.
- [ ] Say the caveats out loud: illustrative examples are illustrative; the maturity progression and MVF standard are evolving proposals.
- [ ] Do not claim the browser proof or the review results were re-run; the guide labels them reported.
- [ ] Only mention the longer F³ vs Agile post if it is published when you upload.
- [ ] Close notifications, hide bookmarks and tabs, check the audio level with a short test clip, record at a readable font size.
- [ ] After upload, set chapters, tags and description from the block above, then link the episode from the Mindblank F³ article (the cross-link issue named in mindblank#62).
- [ ] Do a quick time check: target 10 to 15 minutes. If over, cut the optional lines in the Agile and MFD segments.

## Revision history

- 2026-12-05: first prep draft (mindblank#62). Content taken only from the two live articles and the two drafts linked above.
