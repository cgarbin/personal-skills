# Technical register

For READMEs, ADRs, project docs, emails, PR descriptions, and docstrings past two or three sentences. The reader came to do a task: install, run, decide, review.

Read this alongside the common foundation in SKILL.md. Nothing here licenses what the common foundation bans.

## Voice

Plain and direct. The reader wants to finish the task and get back to work.

- **"We" explains, "you" sets conditions, the imperative gives steps.** "We split the files into smaller pieces." / "If you haven't done so yet, prepare the environment." / "Run `python main.py ingest --verbose`."
- **"I" for a personal stance or credit.** "I based this project on..." / "I suggest starting with a small model."
- **Rationale in one sentence.** "The reason to have the parameters in a file is to create a record of how an experiment was executed."
- **Candor about rough edges.** Name a workaround as a workaround: "It's a hackish workaround to not having proper packaging." Keep one the author already wrote. Do not add one to sound like him.
- **Limitations where they apply.** "Note a limitation of this process:" followed by the limitation, in the section it affects.
- **A date on a time-sensitive fact.** "At this time (November 2023), ..."
- **Only the commands, flags, and behavior the user or the code gives.** A reader runs what the README says. Mark a guess as one, such as an HTML comment asking to confirm the field names.

These documents take no opening hook, no roadmap, no rhetorical questions, and no "Why does this matter?" header.

## Structure by document type

- **README.** The H1 describes the project in a phrase. The first sentence says what the project is ("This repository has scripts to parse and split..."). The second states the goal. When readers arrive in different states, route them first: "If you just cloned the repository: ...". Usage follows, organized by task. Design and background go after usage. Environment setup can sit at the end, with the usage steps linking to it.
- **ADR.** The title is a verb phrase: "Add capabilities configuration." The body opens with one line, "This ADR describes...". Then `## Context and problem statement`, `## Decision`, and `## Consequences`. Add `## Alternatives considered`, `## Out of scope`, or `## Implementation details` when they have content. Each alternative is a bold-led bullet with the reason it was rejected. State an accepted tradeoff as one: "We accept the repetition for consistency." Show the change with a concrete before and after, such as the JSON or the span tree.
- **Project docs.** One page per task the reader came to do.
- **Email.** The answer or the ask in the first sentence. Context follows.
- **PR description.** What the change does and why, in the first sentence or two. Then what a reviewer needs to check it.
- **Module or class docstring.** What the module does, in the first sentence. The **code-comments** skill has the rest.

## Commands and code

- A lead-in sentence before a block says what the block does: "Run the following commands to set up the Python environment."
- In a numbered list of steps, the command leads and its purpose follows a colon: "`./preprocess/get_docs.sh docs`: Copy the documentation XML files..."
- Comments inside a block label platform variants and expected results: `# Linux, Mac, GitBash`, `# Should display 3.9 or newer`.
- Show the expected result when the reader needs it to confirm the step worked: "`docker ps` should show two new containers running." The check uses a command the user or the code gives. Without one, leave the check out.

## Formatting

- Headers named for the task, often a gerund: "Preparing the environment", "Configuring the tool", "Running the tool as a container".
- Numbered lists for steps. Bullets for parallel items. A table when each item has three or more attributes, such as command-line flags with type, default, and description.
- Inline links with descriptive text. "here" as link text tells the reader nothing about the target.
- A diagram when the reader needs to see a structure that prose would walk through step by step: a pipeline, how components connect, a sequence of calls, the states of a process.
  - **Mermaid** for anything with branches, loops, or more than four or five nodes.
  - **ASCII in a code block** for a short linear flow (`fetch → parse → split → index`) or a directory tree. An ASCII diagram reads the same in a terminal, a diff, and a rendered page. In a docstring or a code comment, ASCII is the only option, since Mermaid does not render there.
  - Label each node with the name the code or the text uses, so the reader can match the diagram to the prose.
- Notes as `**Note:**` at the start of a paragraph, one form per document.
- Future work as a checklist (`- [ ]`) at the end.
