import argparse
import json

import yaml

from retrieval.index import build_index, search


def main():
    parser = argparse.ArgumentParser(prog="eval-harness")
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run")
    run.add_argument("--config", required=True)
    args = parser.parse_args()

    config = yaml.safe_load(open(args.config))
    index = build_index(config["corpus"]["path"], config["retriever"])
    results = [search(index, q, config["k"]) for q in load_questions(config)]
    with open(config.get("report", "report.json"), "w") as f:
        json.dump({"results": results}, f, indent=2)


def load_questions(config):
    with open(config["corpus"]["path"] + "/questions.jsonl") as f:
        return [json.loads(line) for line in f]
