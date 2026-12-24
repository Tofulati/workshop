# workshop

A local agent orchestrator built on Ollama and LangGraph. You chat with one agent;
it delegates coding tasks to workers in isolated git worktrees. Each change is
tested and reviewed, and nothing is merged until you approve it.

    chat <-> tools
    chat -> work (one per task) -> merge -> chat
    work: prepare -> execute -> review + test -> judge

## Requirements
Python 3.11+, git (with user.name and user.email set), and [Ollama](https://ollama.com).

## Install

    git clone <your repo url> workshop && cd workshop
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -e .
    ollama pull qwen3.5:4b

## Use

    cd /path/to/your/project
    workshop init      # adds workshop.toml and editable skills, and commits them
    workshop doctor    # checks git, Ollama, the model and the skills
    workshop chat

At the merge prompt, answer `all`, `none`, or task names separated by commas.
Your project needs at least one passing test, and your own edits should be committed.

## Configure (workshop.toml)

| Setting | Default | Meaning |
|---|---|---|
| model | qwen3.5:4b | any tool-capable Ollama model (`OLLAMA_MODEL` overrides) |
| context | 8192 | context window; raise if memory allows |
| reasoning | false | model thinking: slower, sometimes better |
| max_parallel | 1 | tasks running at once |
| max_steps | 20 | limit per agent |
| review | true | reviewer agent on or off |
| test_command | python -m unittest | list form; decides whether a change passes |

Skills live in `.workshop/skills/*.md`. Edit them to change how agents behave.

## LangGraph Studio

    pip install -e ".[studio]"
    cp .env.example .env     # set workshop_REPO
    langgraph dev

With tracing on, prompts and file contents are uploaded to LangSmith.

## Safety
Worktrees protect your branch, not your computer. Agents run Python with your
permissions, so use a container for anything you do not trust.

## Small models
Ask for one small change at a time and name the files. Failed worktrees stay in
`.workshop/worktrees/` for inspection; remove one with `git worktree remove --force <path>`.

## Develop

    python -m unittest discover -s tests

## License
MIT
