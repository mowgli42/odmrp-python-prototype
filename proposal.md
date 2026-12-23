# Proposal: ODMRP Python Prototype

## Why
Faithful, observable Python ODMRP prototype (Join Query / Join Reply, FG mesh, soft-state) with a minimal in-repo Java reference behind the same `ODMRPNode` interface for differential testing. Dual purpose: learning/demo vehicle and future multi-language harness.

## Out of scope (initial)
Real PHY, full mobility models, auth/encryption, multi-process deploy.

## Success
UI can form a mesh and deliver multicast; executable BDD covers core flows; `ODMRPNode` stays the external-impl seam. Details: `design.md`, `specs/`, `DEMO.md`.
