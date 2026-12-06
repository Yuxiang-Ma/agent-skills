# Setup on a new machine (instructions for the coding agent)

Hand this file, or its URL, to Claude Code (or another coding agent) on the new computer:

> Set up my agent skills from https://github.com/Yuxiang-Ma/agent-skills by following SETUP.md in that repo.

The agent should follow the steps below in order and report the result of each check.

## 1. Choose the install mode

Ask the user, unless they already said:

| Mode | When | Result |
|---|---|---|
| **Global** (default) | One person, several projects on this machine | Skills in `~/.claude/skills/`, available in every project |
| **Project** | One repo should carry the skills (shared with collaborators) | Skills in `<repo>/.claude/skills/`, can be committed |
| **Plugin** | Updates through Claude Code's `/plugin update` | Run `/plugin marketplace add Yuxiang-Ma/agent-skills`, then `/plugin install research-kit@yuxiang-agent-skills`; skip to step 4 |

Ask also whether the user wants every skill or only some categories (`./install.sh --categories` lists them).

## 2. Get the repo

```bash
git clone https://github.com/Yuxiang-Ma/agent-skills ~/agent-skills    # or: git -C ~/agent-skills pull --ff-only
cd ~/agent-skills
./install.sh --list
```

On Windows, run these in Git Bash (the installer is a bash script). Keep the clone: later updates are a `git pull`
and a re-run of the same install command.

## 3. Install

```bash
./install.sh --global --status                    # first: see what is already there
./install.sh --global                             # everything
./install.sh --global --category presentation,debug
./install.sh --global --skills poster-making
./install.sh --project /path/to/repo --skills poster-making
```

The installer replaces an installed skill folder with the repo's copy. If `--status` reports `differs` for a skill,
show the user the difference (`diff -r plugins/research-kit/skills/<name> ~/.claude/skills/<name>`) and ask before
overwriting: a local copy may hold deliberate per-project edits.

## 4. Python dependencies of skills that ship scripts

Only skills with a `requirements.txt` need this. Today that is `poster-making`. Use the project's environment
manager if it has one (uv, conda, venv); otherwise a dedicated venv:

```bash
uv pip install -r ~/.claude/skills/poster-making/requirements.txt      # or: python -m pip install -r ...
```

For a plugin install the folder is under `~/.claude/plugins/`; find it with
`find ~/.claude/plugins -path '*skills/poster-making/requirements.txt'`.

## 5. Verify (do not skip; report the output)

```bash
./install.sh --global --status          # the installed skills show "current"
```

For `poster-making`, build the shipped example and check it. All three commands must succeed and `preview.py` must
print `0 issue(s)`:

```bash
S=~/.claude/skills/poster-making                    # or the project / plugin path
export POSTER_SKILL="$S"                            # lets the copied templates find the skill's scripts
T=$(mktemp -d) && mkdir -p "$T/build" && cp "$S"/templates/*.py "$T/build/" && cd "$T/build"
python build_poster.py
python "$S/scripts/preview.py" ../out/poster.pptx ../out/preview.png --panel-top 4.84 --min-pt 40
python "$S/scripts/export_pdf.py" ../out/poster.pptx ../out/poster.pdf && \
  python "$S/scripts/assets_util.py" verify-qr ../out/poster.pdf --expect https://example.org/project/
```

Font errors: the templates use Calibri (posters) and Arial (graphical abstracts).
- **macOS:** Microsoft Office provides these fonts.
- **Linux:** install the metric-compatible Carlito and Liberation Sans (`fonts-crosextra-carlito`,
  `fonts-liberation`). `scripts/fonts.py` finds them by name, or set `POSTER_FONT_DIRS`.
- Run `python "$S/scripts/fonts.py" Calibri Arial` to see what was found.

Finally, start a new Claude Code session (skills are loaded at session start) and confirm the skills appear in its
skill list.

## 6. Updating later

```bash
cd ~/agent-skills && git pull --ff-only && ./install.sh --global --status
```

Then re-run the install command from step 3 for the skills that differ, with the same check before overwriting.

## Notes for the agent

- Install copies, never symlinks: projects may diverge on purpose.
- Do not edit skills inside the clone unless the user asks to change the shared version; changes go back as a
  commit to this repo.
- Each skill's `SKILL.md` names the sibling skills it hands off to (e.g. `slides-making`). Those may not be in this
  repo; when one is missing, say so instead of guessing its contents.
