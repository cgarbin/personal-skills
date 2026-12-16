# Setup

You need python. 3.10 or newer probably (3.11 works, use that).

## Install

pip install -e .

Actually do it in a venv first:

python -m venv .venv
source .venv/bin/activate

then pip install -e .

## Config

Copy configs/example.yaml somewhere and edit it. The corpus path is the important one.

NOTE: the old config format with `corpus_dir` still works but is deprecated (as of v0.2), use `corpus.path`.

## Running

eval-harness run --config my.yaml

Results go to report.json by default.

## Install (GPU)

If you want SPLADE on GPU install torch with CUDA first, see pytorch.org. Then pip install -e .

## Troubleshooting

If you get an import error for eval_harness you probably didn't do pip install -e . (see Install)

Also the venv thing above.
