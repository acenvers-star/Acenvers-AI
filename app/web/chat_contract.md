# Acenvers-AI Floating Chat UX Contract

Acenvers-AI is always a chat assistant, not a replacement dashboard.

## States

1. Floating: compact trigger/pill in the lower corner. It does not obscure primary workflow controls.
2. Compact: small chat panel with context indicator, messages, input, resize handle and expand control.
3. Resizable: user can drag to adjust width/height within safe min/max bounds.
4. Investigation: enlarged chat with evidence cards, graph snippets, citations and action proposal.
5. Full: optional full-height workspace for long investigations while retaining chat semantics.

## Context behavior

The assistant inherits the current surface context from WebsiteTes, NusaTes, Internal V11 or Core:
- product/workspace
- tenant
- object type/id
- filters
- time range
- visible risk/finding/transaction context

The assistant must show the active context in the header and allow the user to remove it.

## Response behavior

Every substantive response can expose:
- answer
- evidence count
- freshness
- confidence
- source/citation list
- affected objects
- recommended next step

A high-risk action is never hidden behind normal chat send; it requires an explicit approval state.

## Interaction principles

- Open/close is smooth and fast.
- Resize is reversible.
- Escape minimizes the panel.
- Reduced-motion mode removes non-essential animation.
- Mobile uses a bottom-sheet pattern while preserving the same chat model.
