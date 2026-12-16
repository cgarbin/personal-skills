# Use Chroma for the dense index

This ADR describes why the dense retriever stores its vectors in Chroma.

## Context and problem statement

The dense retriever needs a vector store that runs locally with no server.

## Decision

We use Chroma in embedded mode.

## Consequences

The index is a folder on disk, and rebuilding it takes about two minutes for the test corpus.
