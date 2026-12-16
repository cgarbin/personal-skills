# Guide

## Preparing a corpus

Put one note per file in a folder, and a questions.jsonl file next to them.

## Writing questions

Each line has a question and the paths of the notes that answer it.

## Running an evaluation

Run `eval-harness run --config my.yaml`.

## Reading the report

The report has one entry per question with the retrieved paths and the scores.

## Comparing retrievers

Change `retriever` in the config and run again with a different `report` path.
