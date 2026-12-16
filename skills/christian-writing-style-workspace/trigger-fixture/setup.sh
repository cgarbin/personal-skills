# Run by trigger-eval.py in each copy of the fixture. A .git folder cannot be
# committed inside this repository, so the history is built here.
set -e
g() { git -c user.name=dev -c user.email=dev@example.com "$@"; }
g init -q -b main
g add -A
g commit -qm "Add retrieval eval harness"
g checkout -qb splade-baseline
sed -i.bak 's/retriever: bm25/retriever: splade/; s/index_format: 1/index_format: 2/' configs/example.yaml
sed -i.bak 's/INDEX_FORMAT = 1/INDEX_FORMAT = 2/; s/!= "bm25"/!= "splade"/' src/retrieval/index.py
rm configs/example.yaml.bak src/retrieval/index.py.bak
g commit -qam "Swap the BM25 baseline for SPLADE"
