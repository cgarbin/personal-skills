#!/usr/bin/env python3
"""Fixtures for what reading a check does not show.

A pattern is readable on its own, so it is covered here only where a bug in it
would be silent: what the sentence splitter treats as a boundary, what the dedup
key collapses, and every skip and exclusion a check makes for a reason the
pattern cannot state.

    scripts/test_scan.py
"""

import tempfile
import unittest
from pathlib import Path

import scan


def sentence_of(n, tail="."):
    return " ".join(["alpha"] * n) + tail


class Scanned(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def hits(self, text, name, suffix=".md"):
        path = Path(self.tmp.name) / f"fixture{suffix}"
        path.write_text(text)
        return [h for h in scan.scan(path, scan.checks_for(path))
                if h.check.name == name]


class LongSentence(Scanned):
    LIMIT = 40

    def test_fires_above_the_limit(self):
        self.assertEqual(len(self.hits(sentence_of(41), "long-sentence")), 1)

    def test_quiet_at_the_limit(self):
        self.assertEqual(self.hits(sentence_of(self.LIMIT), "long-sentence"), [])

    def test_quiet_in_a_unit_that_is_not_prose(self):
        text = sentence_of(60)
        for unit, body in (("table row", "| " + sentence_of(60, "") + " | b |"),
                           ("code fence", "```\n" + text + "\n```"),
                           ("html comment", "<!-- " + text + " -->"),
                           ("display math", "$$ " + text + " $$")):
            with self.subTest(unit=unit):
                self.assertEqual(self.hits(body, "long-sentence"), [])

    def test_a_decimal_does_not_end_a_sentence(self):
        # Split here and one 45-word sentence reads as two short ones.
        text = " ".join(["alpha"] * 22 + ["0.405"] + ["beta"] * 22) + "."
        self.assertEqual(len(self.hits(text, "long-sentence")), 1)

    def test_a_number_before_a_period_still_ends_a_sentence(self):
        text = sentence_of(25, " 0.760.") + " " + sentence_of(25).capitalize()
        self.assertEqual(self.hits(text, "long-sentence"), [])

    def test_an_abbreviation_does_not_end_a_sentence(self):
        text = " ".join(["alpha"] * 20 + ["Fig. 1 and Smith et al. report"] + ["beta"] * 20)
        self.assertEqual(len(self.hits(text, "long-sentence")), 1)

    def test_two_long_sentences_in_one_unit_both_report(self):
        text = sentence_of(41) + " " + sentence_of(45).capitalize()
        self.assertEqual(len(self.hits(text, "long-sentence")), 2)

    def test_the_context_is_the_whole_sentence(self):
        hit = self.hits(sentence_of(60), "long-sentence")[0]
        self.assertEqual(len(hit.context.split()), 60)

    def test_a_list_item_is_measured(self):
        # Long bullets are run-on paragraphs with a dash in front, so they count.
        self.assertEqual(len(self.hits("- " + sentence_of(41), "long-sentence")), 1)

    def test_a_number_counts_as_one_word(self):
        # Forty words with the number whole, forty-one with it split in two.
        text = " ".join(["alpha"] * 37 + ["0.405", "62%", "beta"]) + "."
        self.assertEqual(self.hits(text, "long-sentence"), [])

    def test_a_citation_key_counts_as_one_word(self):
        text = " ".join(["alpha"] * 37 + ["[@sec:coverage]", "beta", "gamma"]) + "."
        self.assertEqual(self.hits(text, "long-sentence"), [])

    def test_a_colon_does_not_join_two_words(self):
        text = " ".join(["alpha"] * 39 + ["reason:", "beta"]) + "."
        self.assertEqual(len(self.hits(text, "long-sentence")), 1)


class Unquantified(Scanned):
    def test_fires_without_a_number(self):
        text = "None recovers more than a small fraction of those concepts."
        self.assertEqual(len(self.hits(text, "unquantified")), 1)

    def test_quiet_when_the_sentence_carries_the_number(self):
        text = "Recall moves a few hundredths, from 0.020 to 0.030."
        self.assertEqual(self.hits(text, "unquantified"), [])

    def test_the_noisy_words_stay_out(self):
        # These fired on correct prose and named no defect.
        for word in ("several", "slightly", "somewhat", "marginally",
                     "minimal", "small"):
            with self.subTest(word=word):
                text = f"The penalty is {word} under both extractors."
                self.assertEqual(self.hits(text, "unquantified"), [])


class ContrastiveVoice(Scanned):
    def test_a_heading_fires(self):
        text = "### 5.4 Low precision is over-inclusion, not invention"
        self.assertEqual(len(self.hits(text, "contrastive-voice")), 1)

    def test_a_table_cell_fires(self):
        self.assertEqual(len(self.hits("| a | Metric configuration, not model behavior |",
                                       "contrastive-voice")), 1)

    def test_a_blockquote_stays_quiet(self):
        # Quoted material is a record of what was sent or said. Editing it
        # misreports the source.
        text = "> A Brief Hospital Course summarizes the trajectory, not the full record."
        self.assertEqual(self.hits(text, "contrastive-voice"), [])


class CommaJoin(Scanned):
    def test_a_serial_list_whose_last_item_looks_finite_stays_quiet(self):
        text = ("The header patterns, the end-boundary list, and the process "
                "that produced them are in Appendix [ref].")
        self.assertEqual(self.hits(text, "comma-join"), [])

    def test_an_introductory_comma_suppresses_a_genuine_join(self):
        # Known cost of skipping a sentence that already holds a comma. Two
        # genuine joins in one manuscript are lost this way.
        self.assertEqual(self.hits("However, the model converged, and the loss plateaued.",
                                   "comma-join"), [])

    def test_a_second_sentence_is_judged_on_its_own(self):
        text = ("It reads notes, labs, and orders. The model converged, "
                "and the loss plateaued at 0.3.")
        self.assertEqual(len(self.hits(text, "comma-join")), 1)

    def test_a_compound_predicate_stays_quiet(self):
        text = "The script reads the artifact, and writes the scores beside it."
        self.assertEqual(self.hits(text, "comma-join"), [])

    def test_a_trailing_participle_stays_quiet(self):
        text = "Recall moves by 0.007, and every interval spanning zero."
        self.assertEqual(self.hits(text, "comma-join"), [])

    def test_a_blockquote_stays_quiet(self):
        self.assertEqual(self.hits("> The model converged, and the loss plateaued.",
                                   "comma-join"), [])


class HtmlComments(Scanned):
    """Half of the dissertation file is drafting comments, which drown the report."""

    NOTE = "<!-- Storyline: the section is aggregation rather than better linking. -->"
    PROSE = "The size difference is aggregation rather than linking."

    def skipped(self, text, name="contrastive-voice"):
        path = Path(self.tmp.name) / "fixture.md"
        path.write_text(text)
        return [h for h in scan.scan(path, scan.checks_for(path), skip_html_comments=True)
                if h.check.name == name]

    def test_a_comment_is_scanned_by_default(self):
        self.assertEqual(len(self.hits(self.NOTE, "contrastive-voice")), 1)

    def test_skip_drops_the_comment(self):
        self.assertEqual(self.skipped(self.NOTE), [])

    def test_skip_keeps_the_prose_around_a_comment(self):
        # A note tight against its paragraph must leave the paragraph in the
        # scan. Nothing reports the loss.
        for placement, text in (("blank line", self.NOTE + "\n\n" + self.PROSE),
                                ("line after", self.NOTE + "\n" + self.PROSE),
                                ("line before", self.PROSE + "\n" + self.NOTE),
                                ("same line", self.NOTE + " " + self.PROSE)):
            with self.subTest(placement=placement):
                self.assertEqual(len(self.skipped(text)), 1)

    def test_a_multiline_comment_is_skipped_whole(self):
        self.assertEqual(
            self.skipped("<!-- Storyline:\nthe rule is a covariate, not a control.\n-->"), [])

    def test_a_comment_marker_inside_a_fence_opens_nothing(self):
        text = "```\nx <!-- y\n```\n\n" + self.PROSE
        self.assertEqual(len(self.skipped(text)), 1)


class DedupLabel(Scanned):
    """A constant label collapses repeats inside one unit and undercounts."""

    def test_two_contrasts_in_one_unit_both_report(self):
        text = "A is x rather than y. B is p rather than q."
        self.assertEqual(len(self.hits(text, "contrastive-voice")), 2)

    def test_two_pointers_in_one_unit_both_report(self):
        text = "Those are the ceilings, so combine those into daily summaries."
        self.assertEqual(len(self.hits(text, "pointer")), 2)

    def test_two_joins_in_one_unit_both_report(self):
        text = ("The model converged, and the loss plateaued. "
                "The cache grew, and the budget held.")
        self.assertEqual(len(self.hits(text, "comma-join")), 2)

    def test_an_em_dash_reports_once_per_comment_line(self):
        # A source file scans comment lines and then every line, at different
        # offsets for the same text, so the dedup key has to ignore offsets.
        self.assertEqual(len(self.hits("# a — b\n", "em-dash", ".py")), 1)


class CommaSo(Scanned):
    """What comma-so skips, and what it still reads."""

    def test_two_in_one_unit_both_report(self):
        text = ("The cache grows, so memory rises. Decode is serial, so its time "
                "grows with the output.")
        self.assertEqual(len(self.hits(text, "comma-so")), 2)

    def test_a_blockquote_stays_quiet(self):
        self.assertEqual(self.hits("> The cache grows, so memory rises.", "comma-so"), [])

    def test_a_table_cell_fires(self):
        text = "| a | Put examples in the prompt, so the model sees the task. |"
        self.assertEqual(len(self.hits(text, "comma-so")), 1)


class TrackingParam(Scanned):
    """The match is the URL alone, so the reported text is what gets edited."""

    URL = ("https://help.rayyan.ai/hc/en-us/articles/4406426903825-Which-reference-"
           "formats-are-compatible-with-Rayyan?utm_source=chatgpt.com")

    def test_the_link_markup_stays_out_of_the_match(self):
        for line in (f"Rayyan lists them ([formats]({self.URL})).",
                     f"Rayyan lists them at <{self.URL}>.",
                     f"Rayyan lists them at {self.URL}."):
            with self.subTest(line=line):
                hits = self.hits(line, "tracking-param")
                self.assertEqual([h.match for h in hits], [self.URL])


class BearHandoff(Scanned):
    """"load-bearing" belongs to concrete-thing, so relation-verb skips it."""

    def test_load_bearing_stays_with_concrete_thing(self):
        for line in ("The comment is load-bearing.", "The comment is load bearing."):
            with self.subTest(line=line):
                self.assertEqual(self.hits(line, "relation-verb"), [])
                self.assertEqual(len(self.hits(line, "concrete-thing")), 1)


class RelationBehind(Scanned):
    """Each skip keeps a sense the rule allows: a position ("falls behind"), an
    idiom ("behind schedule"), or a noun that names the relation ("the reason
    behind")."""

    def test_fires_on_a_relation(self):
        for line in ("The steps, with the value behind each.",
                     "It reports the two design differences behind the admissions."):
            with self.subTest(line=line):
                self.assertEqual(len(self.hits(line, "relation-behind")), 1)

    def test_allowed_senses_stay_quiet(self):
        for line in ("The cohort build ran behind schedule.",
                     "The work behind the scenes took a week.",
                     "Llama falls behind Qwen near 35,000 tokens.",
                     "Llama fell behind Qwen.", "Llama would fall behind Qwen.",
                     "The reason behind the operation is not visible.",
                     "The reasoning behind each check is in the script.",
                     "The rationale behind the cap is memory."):
            with self.subTest(line=line):
                self.assertEqual(self.hits(line, "relation-behind"), [])


class Semicolon(Scanned):
    """The rule is about a clause join. Markup holds semicolons of its own."""

    def test_markup_stays_quiet(self):
        for unit, line in (("pandoc citation", "The two studies agree [@smith2023; @jones2022]."),
                           ("html entity", "The cell reads 0.31&nbsp;(0.02) in every run."),
                           ("latex spacing", "The interval is 0.4\\;to\\;0.6 in the caption."),
                           ("inline code", "Run `for f in *.md; do` over the drafts."),
                           ("code fence", "```\nfor f in *.md; do echo $f; done\n```")):
            with self.subTest(unit=unit):
                self.assertEqual(self.hits(line, "semicolon"), [])

    def test_a_join_next_to_markup_still_fires(self):
        text = "Pass `--only` to name a check; the opt-in list is in the help."
        self.assertEqual(len(self.hits(text, "semicolon")), 1)

    def test_two_joins_in_one_unit_both_report(self):
        text = "The cache grew; the budget held. The loss fell; recall held."
        self.assertEqual(len(self.hits(text, "semicolon")), 2)


class Pointer(Scanned):
    def test_the_head_noun_silences_it(self):
        for line in ("Those runs are ceilings and baselines for extraction.",
                     "These instructions are the structured prompt."):
            with self.subTest(line=line):
                self.assertEqual(self.hits(line, "pointer"), [])

    def test_that_and_this_are_left_to_the_read(self):
        # Widening the stems to "that" fires on every relative clause in the
        # file. On "This is" it fires on the sense that stays.
        for line in ("The row that is empty stays.",
                     "This is a limit of the task."):
            with self.subTest(line=line):
                self.assertEqual(self.hits(line, "pointer"), [])

    def test_a_table_cell_fires(self):
        text = ("| Rolling summarization | Summarize each note, combine those "
                "into daily summaries. | GPT-3.5 |")
        self.assertEqual(len(self.hits(text, "pointer")), 1)

    def test_a_blockquote_stays_quiet(self):
        self.assertEqual(self.hits("> We combine those into daily summaries.",
                                   "pointer"), [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
