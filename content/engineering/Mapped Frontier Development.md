---
publish: true
title: Mapped Frontier Development (MFD)
id: mapped-frontier-development
mindblank: true
status: published
description: Map product intent, delivery boundaries and verification before advancing the engineering frontier.
tags: [engineering, methodology, mfd, verification]
updated: 2026-12-02
---
# Mapped Frontier Development (MFD)

Mapped Frontier Development is a method for making the intended product boundary explicit before material implementation and reconciling delivered work against that boundary. It gives humans and coding agents a shared map of what we are building, why it matters, what is authorized and how we will know it works.

The map should evolve with the product. Its purpose is to reduce ambiguity and repeated decisions, not to turn every small change into a bureaucratic exercise.

## The delivery loop

1. Discover the current state and define the desired outcome.
2. Map scope, constraints, dependencies, non-goals and unresolved decisions.
3. Establish acceptance criteria, a verification strategy and appropriate authorization.
4. Divide the work into independently useful, testable slices.
5. Implement, review and integrate within the agreed boundaries.
6. Reconcile implementation against the map, record evidence and update what is known.

Use a lightweight version of this loop for low-risk changes and fuller discovery for material product, architecture, data, security or operational changes.

## Evidence is part of the deliverable

For each feature, identify the applicable verification layers:

- Unit tests for behavior and invariants.
- Integration or contract tests for interactions.
- End-to-end or consumer proof for the actual workflow.
- Post-build live smoke verification when applicable.

If a layer does not apply, record why, who owns that judgment and what evidence replaces it. Screenshots and demos can complement behavioral proof; they do not automatically replace it.

Keep implemented, verified and shipped distinct. An internal integration result is not evidence of a public release.

## Deliverables that make the map useful

A practical project map may contain an outcome or product promise, scoped requirements, an architecture or interface description, milestone slices, acceptance criteria, verification commands, decision records and links to immutable evidence. Choose artifacts according to the size and risk of the work.

Delegating implementation does not delegate unlimited authority. Approval for one change does not automatically authorize deployment or unrelated changes.

## Example

For a new project dashboard, a first slice could prove that a user can create a project, save it, reopen it and retrieve the same definition through a documented interface. Test that workflow and record its limits before adding complex automation.

This is an illustrative scenario, not a claim of a deployed product.

## How F³ fits

[[Functional Foundation First|Functional Foundation First (F³)]] is the complementary philosophy: prove a dependable foundation and useful primitives before expanding breadth or polish. MFD supplies the shared map, acceptance boundaries and evidence; F³ guides the order in which value is established.

## Related

- [[Functional Foundation First|Functional Foundation First (F³)]]: the engineering philosophy MFD pairs with.
- [[First Working Slice|The First Working Slice]]: a worked example of F³ in practice.

*Status: introductory public explanation of an evolving methodology. It is not a complete normative specification, a versioned tool release or an authorization policy. Editorial revision: December 2, 2026.*
