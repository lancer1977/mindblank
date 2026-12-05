---
title: "F³ vs. Agile: where do the first increments go?"
published: false
description: Functional Foundation First is not a rival to Agile. It is a proposal about what the first usable increments should prove.
tags: agile, softwareengineering, ai, testing
canonical_url: https://notes.polyhydra.app/engineering/Functional-Foundation-First
---

> DRAFT for owner review; not published. This file sits outside `content/` and has no `publish:` or `mindblank:` frontmatter on purpose. The `canonical_url` returned 404 when this was written; confirm it is live before posting. Posting to Dev.to is an owner action.

Every few months someone asks me whether Functional Foundation First (F³) is "anti-Agile". It is a fair question, because F³ puts the word "foundation" in the name, and the history of software has plenty of foundation-first projects that disappeared into infrastructure and never shipped anything.

So here is a plain answer, followed by the part I find more interesting: the two ideas do not compete on the same axis. Agile is mostly a claim about how you organize work and respond to change. F³ is a proposal about what your first usable increments should prove. You can hold both.

## What I mean by each

**Agile**, as written in the [Agile Manifesto](https://agilemanifesto.org/), values individuals and interactions, working software, customer collaboration and responding to change. It says nothing that requires a particular architecture or a particular first sprint. It is a set of values and principles, and teams adopt them in very different ways.

**F³** is an engineering philosophy I have been writing up. The one-line version:

> Build foundations that earn our trust, primitives that invite experimentation, and products that emerge from their composition.

The practical idea is the **Minimum Viable Foundation (MVF)**. A Minimum Viable Product (MVP) tests whether a user finds value. An MVF tests something different: whether the underlying capability is dependable. Both matter, and they answer different questions. An MVF should have a bounded contract, repeatable tests, observable behavior, a safe recovery path and a working consumer appropriate to its risk. It does not need a finished interface.

A caveat up front, because it affects how you should read the rest: the maturity progression and the MVF standard are evolving proposals. I am not claiming universal adoption, a released specification, or a controlled study showing that F³ beats anything. What follows is an argument, not a benchmark.

## Where they agree

Most of the supposed conflict dissolves once you list the shared ground.

- **Small, usable increments.** F³'s doctrine says work should ship in increments that a real user or a reference consumer can exercise. That is the Agile "working software" principle in different clothes.
- **No speculative infrastructure.** F³ explicitly says infrastructure with no consumer yet should not be built ahead of the increment that needs it, unless the issue records why. This is the same instinct as "simplicity, the art of maximizing the amount of work not done".
- **Learning from real usage.** F³ asks projects to iterate through real usage without destabilizing the foundation. That is feedback loops, which is the heart of Agile.
- **Late change is welcome.** The maturity levels apply per capability, not as a waterfall, and experiments can run in parallel with stable work. If your picture of F³ is "design the platform for six months, then build the app", that is not what the doctrine says.

## Where they pull in different directions

The differences are real, and they are mostly about emphasis.

**1. What the first increment is allowed to be.** In many Agile practices, the first increment is a thin vertical slice a user can see: a screen, a flow, a demo. That is a good default for discovering whether anyone wants the thing. F³ asks a second question about that slice: can it be trusted? If the slice works in a demo but fails silently, cannot recover from a restart, or only works against seeded data, F³ would call it implemented, not delivered.

**2. How "done" is measured.** "Working software" is a powerful phrase, and it is also vague. F³ tries to make it sharper by keeping four states apart: _reported_ (someone said so), _implemented_ (the code exists), _verified_ (checked against stated acceptance with evidence) and _operationally proven_ (observed in the running system through the real journey). A merged pull request does not imply any of those on its own. Agile teams often already do this through a definition of done. F³ just insists that the definition names the state being claimed.

**3. Fixture versus live evidence.** F³ asks that every piece of evidence be labelled as fixture (seeded, stubbed or recorded data) or live (real runtime, real dependencies, real data path). A fixture result must not be reported as a live one. Sprint demos are famously friendly to fixtures. This rule is not anti-demo; it only asks that the label be honest.

**4. Primitives as a deliverable.** F³ treats a small, finished, composable capability, with a contract, tests and an owner, as a legitimate outcome in its own right, even before a product exists around it. Agile does not forbid that, but a backlog written only in user stories tends to under-count it, because a primitive often has no direct user story.

**5. Exploration is labelled.** F³ encourages raw command-line tools, APIs and terminal interfaces as proofs of concept, because they reveal the structure of a capability without hiding it behind polish. But it asks that they be marked exploratory, kept apart from stable contracts, and given a stated condition for promotion or retirement. Spikes exist in Agile too; F³ just wants the spike to say what it is.

## A small worked example

Take a made-up project: a service that watches a team's builds and posts a daily digest of failures. This is an illustrative scenario, not a real deployment.

**A typical product-first backlog** might look like this:

1. As a team lead, I can see a digest page with last night's failures.
2. As a team lead, I can filter by project.
3. As a team lead, I get the digest in chat at 9am.
4. As an admin, I can add a project.

Sprint one delivers a good-looking digest page, populated from a sample data file so the demo is stable. Sprint two adds the filter. The reviewers are pleased.

This is not a bad plan. The risk is what it has not yet tested. Nobody has found out whether the service can read real build results, whether it handles a build system outage, or whether two runs at 9am send the digest twice.

**An F³-shaped plan** keeps the same product goals but changes what the first increments must prove:

1. _MVF._ A single command reads real build results for one project, produces a digest, and exits non-zero with a clear message when the source is unreachable. Tests cover the contract. A rerun does not send a duplicate. A teammate other than the author uses the command for a week as the reference consumer. Evidence is labelled: the unit tests are fixture evidence, the week of real use is live evidence.
2. _Primitive._ The "read build results" part is extracted into a small module with its own contract and owner, because the next idea (a release dashboard, say) will want it too.
3. _Proof of composition._ The digest and a second consumer both use that module in a real workflow.
4. _Product experience._ Now build the page, the filters and the 9am chat message, and validate usability. The page displays real data because the foundation produces it.

The second plan is slower to produce a screenshot, and I will not pretend otherwise. It is faster to produce a digest that someone trusts. Which trade is right depends on how costly a wrong or missing digest is, which is exactly what "requirements proportional to risk" in the F³ proposal is for. A throwaway internal script does not need a recovery story. A service people rely on for incident response probably does.

Note that plan two is still iterative and still ships usable increments every step. It is Agile in everything except the claim about what the first increment should prove.

## An honest list of F³'s weaknesses

A fair comparison has to be fair to the other side, so here is where I think F³ can go wrong.

- **It can become an excuse for gold-plating.** "Foundation" is a seductive word. The guard is the "usable increments first" rule: a foundation needs a real consumer, even if that consumer is a command-line script and a colleague.
- **It adds vocabulary.** MVF, primitives and evidence levels are more words to learn. If a team already has a crisp definition of done and a habit of live verification, F³ may add little beyond naming.
- **It is young.** The progression is a proposal. I have used it to frame planning for automation work, but I do not have the kind of data that would justify a strong claim that it outperforms alternatives.
- **Risk judgment is still on you.** "Proportional to risk" is a principle, not a formula. Two reasonable people will disagree about how much foundation a given project deserves.

## Where F³ seems most useful

F³ earns its keep when the cost of looking done while not being done is high. Three situations come to mind:

- **Automation and agent-driven work.** When software or an AI agent reports success, "reported" and "operationally proven" can diverge sharply. Keeping those states separate is cheap insurance.
- **Capabilities that other things will build on.** A shared module with a weak contract taxes every future consumer.
- **Anything with a recovery story.** If a failure mid-run can cause duplicate or lost work, that is better discovered in the first increment than in the fifth.

For a content site, a prototype to test demand, or a one-week experiment, plain product-first Agile is probably the better fit, and F³ itself says exploration is a legitimate level.

## The short version

F³ is not a replacement for Agile, and I would be suspicious of anyone who presents it as one. Think of it as an extra question you ask of each early increment, in addition to "does a user see value?": **"what has this actually proven, and with what kind of evidence?"**

If you want to try it, you do not need to adopt anything. Pick one capability on your current backlog. Write down what state you can honestly claim for it today: reported, implemented, verified or operationally proven. Label its evidence as fixture or live. Then decide whether the next increment should move that state forward before you add more surface area.

If that exercise tells you nothing new, your process is already doing the work, and you can ignore F³ with a clear conscience. If it surprises you, that is the useful part.

_Status: owner-endorsed philosophy; the maturity progression and MVF standard are evolving proposals, not a claim of universal adoption or a released normative specification. The worked example is illustrative. The canonical, versioned text lives on the Mindblank F³ page linked as this article's canonical URL._
