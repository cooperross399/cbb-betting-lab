"""The workflows' invariants, parsed and executed rather than grepped.

Two families of rule live here, and the difference between them is the whole
reason this file was rewritten.

**The corpus rules** read every file under `.github/workflows/`: which
workflows may hold `contents: write` and where each may push (GitHub cannot
scope that permission to a ref, so a token that may write `card-feed` may
write `main`, and this file is the only scope there is); that nothing stages
a working tree wholesale; that the secrets context reaches a process only
through an `env:` mapping and never a command line; that the credit-spending
probe and purchase carry no cron; that every script a workflow names exists.
These used to be regular expressions over raw lines. A regex over a line
proves only that a spelling is absent: `git  push` with two spaces, a push
behind a `&&`, a `${{ secrets['X'] }}` bracket accessor, and `python-version:
3.10` — the YAML float 3.1 — all walked past the rules that "checked" them.
Every rule now reads `yaml.safe_load`'s tree, and the shell rules read the
joined logical lines of each `run:` block through `shlex`.

**The gate rules** apply to the three workflows whose green tick is a claim
about this repository — `tests.yml`, which is the required status check named
`Tests`; `ledger-guard.yml`, whose tick says no recorded hypothesis was
removed; and `policy-gate.yml`, whose tick says every allowlisted market is
backed by a receipt a person signed — and they are the reason branch
protection would mean anything. Until this file nothing pinned that check: the job could
be renamed (a required context that no job reports stays pending forever and
reads as nothing to merge over), emptied (`echo` in place of `pytest`),
disabled (`if: false`, `continue-on-error`), narrowed (`-x`, a positional
path, `PYTEST_ADDOPTS` in an `env:` nobody reads), moved onto a matrix (which
renames the context to `Tests (3.12)`), or deleted, and the suite stayed
green because the suite does not read the file that runs it. Every one of
those is reproduced in the self-regression half of this file and rejected.

DO NOT MATCH TEXT. EXECUTE THE THING AND OBSERVE WHAT IT DOES.
--------------------------------------------------------------
The swallow rule does not read a run block for `|| true`. It writes the block
to a sandbox, replaces every command word with a shell function of known exit
status, runs it under `bash -e` — the shell GitHub runs a `run:` block with —
and reads the exit code. That is what catches `if ! cmd; then echo; fi`,
`set +e`, `set +o pipefail`, `trap 'exit 0' ERR`, a swallow behind a function,
a backgrounded gate, and every future rewording, because none of those is a
spelling: they are all the same observable, a block that reaches its end
after a command in it failed. Nothing real runs — PATH is an empty directory
and a command that reaches the shell without a stub is reported as
"unmodelled", which is a failure of the check and not a pass.
`test_nothing_real_runs_under_the_stub_harness` is the proof.

The byte-compile step is executed the same way. `python -m compileall src`
exits 0 when `src/` does not exist — measured, not recalled — so the block is
run in a sandbox with no such directory, every stub succeeding, and must exit
non-zero; then with the directories present, and must exit zero.

What this file cannot see is written into
`test_the_disclosed_holes_are_real`, asserted open, so a hole that closes
turns the file red and the sentence gets rewritten rather than outliving the
fix. The rules that are still textual — the credential-on-a-command-line
rule, the process-substitution and launcher bans — are labelled as such.

CBB is PUBLIC and main is protected. Measured 2026-09-05 with
`gh api repos/cooperross399/cbb-betting-lab/branches/main/protection`:
`required_status_checks.contexts` is `["Tests"]`, `enforce_admins.enabled` is
true, and `allow_force_pushes` and `allow_deletions` are both false. So the
context this file pins IS the context protection requires, and a red `Tests`
holds the merge button rather than only being a fact in the pull request.
An earlier version of this docstring said the repository was private and that
nothing on GitHub's side gated a merge; it carries the command now so the
next session re-measures instead of trusting it.

No rule in this file reads that API — the suite runs offline and with no
credential, and that is deliberate. The two limits that fall out of the same
payload are recorded in `test_the_disclosed_holes_are_real` rather than
enforced here: `Ledger Guard` is not a required context, and
`required_status_checks.strict` is false.
"""

from __future__ import annotations

import gzip
import hashlib
import importlib.util
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Callable, Iterator, NamedTuple

import pytest
import yaml


PROJECT_ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS_DIR = PROJECT_ROOT / ".github" / "workflows"

#: The required status check context. GitHub reports a job under its `name:`,
#: so this is the string branch protection (when it is on) asks for, and the
#: string every rule in the gate family is anchored to.
REQUIRED_CHECK = "Tests"
TESTS_WORKFLOW = "tests.yml"
LEDGER_WORKFLOW = "ledger-guard.yml"
#: The check that makes "in a pull request whose policy gate is green" a
#: sentence about something. Held to the gate rules like the other two: it is
#: not operational, holds no credential, and its tick is a claim.
POLICY_GATE_WORKFLOW = "policy-gate.yml"
#: The context the policy gate reports under, spelled the way GitHub spells
#: it: a check is reported under its JOB's `name:`. Written as a literal
#: rather than imported, the way `REQUIRED_CHECK` is; `tests/
#: test_contract_strings.py` is what holds this spelling, CLAUDE.md's contract
#: table and `staging_provider_policy.POLICY_GATE_CHECK` to each other, and a
#: rename that misses any of them fails there and here rather than silently.
POLICY_GATE_CHECK = "Policy Gate"
#: The job id that reports it. Pinned so that
#: `test_exactly_one_job_in_the_corpus_reports_the_policy_gate_check` names
#: the one job it expects rather than counting to one.
POLICY_GATE_JOB_ID = "receipts"
#: The environment variable a step writes to contribute to the JOB summary.
#: It is a per-STEP file whose contents are concatenated, so a sibling step
#: appending to its own copy puts text into the same summary the checker
#: writes — text no scrub inside the checker can ever reach.
STEP_SUMMARY_VARIABLE = "GITHUB_STEP_SUMMARY"
#: The only actions the policy gate's job may run beside the receipt checker.
#: An action is somebody else's code with a write handle on the job summary,
#: which is exactly why this tuple pins WHICH actions may run and can say
#: nothing about what they write: their code is not in this tree. So the
#: gate's summary has exactly one author among the steps this repository
#: wrote, and these two are trusted rather than checked. That gap is spelled
#: out under WHAT IT DOES NOT ENFORCE in the docstring of
#: `check_only_the_receipt_checker_writes_the_gates_job_summary`, and a test
#: below holds it open.
POLICY_GATE_PERMITTED_ACTIONS = ("actions/checkout", "actions/setup-python")
#: The script the gate's step must actually invoke, spelled as the workflow
#: spells it. Pinned as a whole first argument, the way the junit gate is.
RECEIPT_CHECKER = "scripts/check_allowlist_receipts.py"

#: The workflows whose run blocks are executed under stubs and held to the
#: gate rules. The other six are operational: they hold credentials on
#: purpose, keep going on purpose (`continue-on-error` on a report step so the
#: evidence still uploads), and are covered by the corpus rules only.
GATE_WORKFLOWS = frozenset({TESTS_WORKFLOW, LEDGER_WORKFLOW, POLICY_GATE_WORKFLOW})

#: The junit gate and the ledger gate, by file name. The evidence chain in
#: tests.yml is pytest -> junit -> this script; every rule about that chain
#: reads one of its two ends.
GATE_SCRIPT = "check_test_results.py"
LEDGER_SCRIPT = "check_ledger_append_only.py"

#: The credential names no gate workflow may bind into an `env:`. The suite
#: must pass without either, and its absence is the proof that no test
#: depends on a live provider.
CREDENTIAL_NAMES = frozenset({"CBB_ODDS_API_KEY", "CBBD_API_KEY", "KENPOM_API_KEY", "CBD_USER", "CBD_PW", "CBD_EMAIL"})

#: The CLOSED SET of workflows allowed to write to this repository, and the
#: one ref each may write. GitHub cannot scope `contents: write` to a ref, so
#: this mapping is the scope. A workflow absent from it may not hold the
#: permission at all, and a writer may push to its own ref and no other: a
#: capture must never be able to overwrite a card.
WRITERS: dict[str, str] = {
    "cbb-gameday-refresh.yml": "refs/heads/card-feed",
    "line-movement.yml": "refs/heads/line-movement",
}

#: Credit-spending discovery runs on dispatch only. A cron on either is a
#: standing order to re-answer a settled question at full price.
NO_CRON_WORKFLOWS = ("provider-retention-probe.yml", "historical-purchase.yml")

#: The `secrets` CONTEXT being reached into, in any spelling GitHub accepts:
#: dot, bracket, paren, any casing. A rule that knew one punctuation mark was
#: defeated by typing a different one, and `${{ toJSON(secrets) }}` needs
#: none of them and interpolates every secret at once.
SECRET_REFERENCE = re.compile(r"(?i)\bsecrets\s*[.\[)]")
GITHUB_EXPRESSION = re.compile(r"(?s)\$\{\{.*?\}\}")
SECRETS_WORD = re.compile(r"(?i)\bsecrets\b")

OR_LIST = re.compile(r"\|\|(?!\|)")
NONZERO_EXIT = re.compile(r"\bexit\s+[1-9]")
CONDITION = re.compile(r"^\s*(?:if|elif|while|until)\b")
DISABLES_ERREXIT = re.compile(r"\bset\b[^;&|]*\+(?:[a-z]*e[a-z]*\b|o\s+(?:errexit|pipefail)\b)")
ENABLES_PIPEFAIL = re.compile(r"^\s*set\b[^;&|]*-[a-zA-Z]*o\s+pipefail\b")
DISABLES_PIPEFAIL = re.compile(r"\bset\b[^;&|]*\+o?\s*pipefail\b")
PIPELINE = re.compile(r"(?<!\|)\|(?!\|)")
#: A script piped into `tee`, whose status is tee's unless the block sets
#: pipefail. Continuations are joined before this is applied, so the flags
#: between the script and the pipe do not hide it.
SCRIPT_THROUGH_TEE = re.compile(r"\bpython\b[^|]*\|\s*tee\b")
#: A pipeline with no pipe character: `<(cmd)` runs in a subshell whose status
#: nothing propagates. A construct ban, labelled as one.
PROCESS_SUBSTITUTION = re.compile(r"[<>]\(")
#: A single `&` that is not `&&`, `>&` or `&>`: errexit does not apply to an
#: asynchronous command and `wait` with no argument returns 0.
BACKGROUND = re.compile(r"(?<![&>])&(?![&>])")
#: The same capability without the operator. An enumeration, labelled as one.
ASYNC_LAUNCHER = re.compile(r"\b(?:setsid|coproc)\b")
CONTINUATION = re.compile(r"(?:\\|\|\||&&|\|)$")

#: pytest flags that stop the run early, narrow it, reconfigure it, or launder
#: its evidence. Both spellings of every alias: a flag banned as `-x` and
#: allowed as `--exitfirst` is not banned. `--override-ini`/`-o`,
#: `--config-file`/`-c` and `--confcutdir` reconfigure rather than select, and
#: `testpaths` is one of the things they reconfigure. `--runxfail` disarms the
#: gate: the junit then records an xpass as a plain pass.
NARROWING_PYTEST_LONG_FLAGS = frozenset(
    {
        "--maxfail", "--ignore", "--ignore-glob", "--deselect", "--exitfirst",
        "--override-ini", "--config-file", "--confcutdir", "--runxfail",
        "--collect-only", "--co", "--last-failed", "--lf", "--stepwise", "--sw",
        "--stepwise-skip", "--sw-skip", "--stepwise-reset", "--sw-reset",
    }
)
#: Matched as letters inside a short-option cluster, so `-xq` and `-qcci.ini`
#: are caught too.
NARROWING_PYTEST_SHORT_FLAGS = frozenset("xkmoc")
PYTEST_ADDOPTS = "PYTEST_ADDOPTS"
PYTEST_ADDOPTS_TOKEN = re.compile(r"(?i)\bPYTEST_ADDOPTS\b")
JUNIT_FLAGS = frozenset({"--junit-xml", "--junitxml"})
#: The WHITELIST. Everything the suite line may carry besides its junit flag,
#: and nothing else. A blocklist of narrowing flags is a list of spellings and
#: it let `--version`, `-h` and `--help` straight through — each of which exits
#: 0, runs no test and writes no junit, so a junit already sitting at the gated
#: path became this run's evidence and the clean-tree check saw nothing move.
#: A whitelist has no such hole to find: an argument nobody wrote down is
#: refused whether or not anybody thought of it.
SUITE_ARGUMENT_WHITELIST = frozenset({"-q", "-rs"})
#: The junit may only be written under the runner's temp directory, in either
#: spelling. A path inside the checkout can be a tracked file.
RUNNER_TEMP_PREFIXES = ("$RUNNER_TEMP/", "${{ runner.temp }}/")
#: The gate's command line, pinned as a whole rather than searched for as a
#: substring. `: python scripts/check_test_results.py <path>` CONTAINS the
#: script and the path and runs nothing.
GATE_COMMAND_SHAPE = ("python", "scripts/" + GATE_SCRIPT)
GATE_MARKER_FLAG = "--newer-than"
#: `python -m pytest` searches the working directory before site-packages.
SAFE_PATH_VARIABLE = "PYTHONSAFEPATH"
BRACED_VARIABLE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}(?![A-Za-z0-9_])")
SHELL_OPERATOR_TOKENS = frozenset(
    {"|", "||", "&&", "&", ";", ";;", ">", ">>", "<", "<<", "2>", "&>", "(", ")"}
)
COMMAND_TERMINATORS = frozenset(";|&<>(){}\n")
#: `shell:` values that leave a block under the shell the executed rules grade
#: it under. Anything carrying an argument (`bash {0}` drops the `-e`), a
#: path, another interpreter or whitespace is a custom command line.
SAFE_SHELLS = frozenset({"bash", "sh"})
#: The only `if:` a step in the evidence chain may carry: it WIDENS when the
#: step runs. Every other expression can evaluate false.
PERMITTED_CHAIN_CONDITION = "always()"
#: GitHub's ceiling on `timeout-minutes` for a job. A larger value parses and
#: is silently reduced to this, so `historical-purchase.yml` declaring 1440
#: promised itself a day and was always going to be killed at six hours. The
#: parser accepts it; only this rule refuses it.
GITHUB_JOB_TIMEOUT_CEILING_MINUTES = 360
#: The runner family the executed rules model. GitHub's default shell is
#: `bash -e {0}` on Linux and `pwsh` on Windows, with no `shell:` key
#: appearing anywhere — so the runner IS a shell declaration.
LINUX_RUNNER = re.compile(r"^ubuntu-")


# --------------------------------------------------------------------------
# Reading the corpus.
# --------------------------------------------------------------------------


def workflow_files_in(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted(p for p in directory.iterdir() if p.is_file() and p.suffix in {".yml", ".yaml"})


WORKFLOW_FILES = workflow_files_in(WORKFLOWS_DIR)
GATE_FILES = [p for p in WORKFLOW_FILES if p.name in GATE_WORKFLOWS]

every_workflow = pytest.mark.parametrize("path", WORKFLOW_FILES, ids=[p.name for p in WORKFLOW_FILES])
every_gate_workflow = pytest.mark.parametrize("path", GATE_FILES, ids=[p.name for p in GATE_FILES])


def load(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def triggers(document: Any) -> Any:
    """The `on:` block, whichever of its two keys it landed under. Bare `on` is
    a YAML 1.1 boolean and lands under `True`; quoted it lands under `"on"`."""
    if isinstance(document, dict):
        if "on" in document:
            return document["on"]
        if True in document:
            return document[True]
    return None


def trigger_config(document: Any, event: str) -> Any:
    """The configuration of one event, or `False` if the event is absent.

    `None` means the event is present with no configuration (`pull_request:`
    on its own), which is distinct from absent."""
    trigger = triggers(document)
    if isinstance(trigger, dict):
        return trigger[event] if event in trigger else False
    if isinstance(trigger, list):
        return None if event in trigger else False
    if isinstance(trigger, str):
        return None if trigger == event else False
    return False


def mappings(node: Any) -> Iterator[dict]:
    """Every mapping in the document, at any depth. Placement is half the
    rule: a `permissions:` or an `env:` on a step is as dangerous as one at
    the top."""
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from mappings(value)
    elif isinstance(node, list):
        for item in node:
            yield from mappings(item)


def jobs_of(document: Any) -> dict[str, dict]:
    jobs = document.get("jobs") if isinstance(document, dict) else None
    if not isinstance(jobs, dict):
        return {}
    return {str(k): v for k, v in jobs.items() if isinstance(v, dict)}


def steps_of(job: dict) -> list[dict]:
    steps = job.get("steps")
    return [s for s in steps if isinstance(s, dict)] if isinstance(steps, list) else []


def steps_using(document: Any, action: str) -> Iterator[dict]:
    for mapping in mappings(document):
        uses = mapping.get("uses")
        if isinstance(uses, str) and uses.split("@", 1)[0] == action:
            yield mapping


def run_blocks(document: Any) -> Iterator[tuple[str, str]]:
    for mapping in mappings(document):
        command = mapping.get("run")
        if isinstance(command, str):
            yield str(mapping.get("name", "<unnamed step>")), command


def commands(block: str) -> list[str]:
    """The LOGICAL lines of a run block that bash will execute: comments
    dropped, continuations joined. `pytest \\` on one line and `-k slow` on
    the next hid the `-k` from every line-shaped rule."""
    joined: list[str] = []
    for raw in block.splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if joined and CONTINUATION.search(joined[-1]):
            previous = joined[-1]
            if previous.endswith("\\"):
                previous = previous[:-1].rstrip()
            joined[-1] = f"{previous} {line}"
        else:
            joined.append(line)
    return [line[:-1].rstrip() if line.endswith("\\") else line for line in joined]


def tokens(line: str) -> list[str]:
    try:
        return shlex.split(line)
    except ValueError:
        return line.split()


def simple_commands(line: str) -> list[list[str]]:
    """The line split into its commands at shell operators, each as tokens.

    `cd x && git push origin HEAD:refs/heads/y` is two commands, and the push
    is the second. A regex anchored at the start of the line never saw it."""
    found: list[list[str]] = []
    current: list[str] = []
    for token in tokens(line):
        if token in SHELL_OPERATOR_TOKENS:
            if current:
                found.append(current)
            current = []
            continue
        current.append(token)
    if current:
        found.append(current)
    return found


# --------------------------------------------------------------------------
# The stub harness: run the block, read the exit code.
# --------------------------------------------------------------------------

HARNESS_SHELL = shutil.which("bash")

SHELL_KEYWORDS = frozenset(
    {"if", "then", "else", "elif", "fi", "for", "while", "until", "do", "done", "case",
     "esac", "in", "function", "select", "time", "coproc", "!", "{", "}", "[[", "]]"}
)
SHELL_BUILTINS = frozenset(
    {"set", "unset", "exit", "return", "echo", "printf", "test", "[", "]", ":", "true",
     "false", "cd", "pwd", "read", "eval", "exec", "export", "local", "shift", "trap",
     "source", ".", "wait", "break", "continue", "declare", "typeset", "let", "mapfile",
     "readarray", "alias", "unalias", "bind", "builtin", "caller", "command", "compgen",
     "complete", "dirs", "disown", "enable", "fc", "fg", "bg", "getopts", "hash", "help",
     "history", "jobs", "kill", "logout", "popd", "pushd", "readonly", "suspend", "times",
     "type", "ulimit", "umask", "shopt"}
)
STUB_SAFE_NAME = re.compile(r"^[A-Za-z_./][A-Za-z0-9_./+-]*$")
PREFIX_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*\+?=")
COMMAND_NOT_FOUND = re.compile(r"[:\s]([^:\s]+): command not found")
RUNNER_FILE_VARIABLES = ("GITHUB_STEP_SUMMARY", "GITHUB_OUTPUT", "GITHUB_ENV", "GITHUB_PATH")
VARIABLE_WITH_DEFAULT = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\s*:?[-=+?]")
VARIABLE_BRACED = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)")
VARIABLE_BARE = re.compile(r"\$([A-Za-z_][A-Za-z0-9_]*)")


def _uncommented(block: str) -> str:
    return "\n".join(l for l in block.splitlines() if not l.strip().startswith("#"))


def _shell_regions(text: str) -> list[str]:
    """The text with `$(...)` and backtick spans lifted out, plus those spans.
    A command inside a substitution still runs, so it still needs a stub."""
    outer: list[str] = []
    inner: list[str] = []
    index, size = 0, len(text)
    while index < size:
        character = text[index]
        if character == "'":
            close = text.find("'", index + 1)
            close = size if close < 0 else close
            outer.append(text[index: close + 1])
            index = close + 1
            continue
        if character == "\\":
            outer.append(text[index: index + 2])
            index += 2
            continue
        if text.startswith("$(", index):
            depth, cursor = 1, index + 2
            while cursor < size and depth:
                if text[cursor] == "'":
                    close = text.find("'", cursor + 1)
                    cursor = (size if close < 0 else close) + 1
                    continue
                if text[cursor] == "\\":
                    cursor += 2
                    continue
                if text[cursor] == "(":
                    depth += 1
                elif text[cursor] == ")":
                    depth -= 1
                cursor += 1
            inner.append(text[index + 2: max(cursor - 1, index + 2)])
            outer.append(" ")
            index = cursor
            continue
        if character == "`":
            close = text.find("`", index + 1)
            close = size if close < 0 else close
            inner.append(text[index + 1: close])
            outer.append(" ")
            index = close + 1
            continue
        outer.append(character)
        index += 1
    regions = ["".join(outer)]
    for span in inner:
        regions.extend(_shell_regions(span))
    return regions


def _scan_command_words(region: str, found: list[str]) -> None:
    current: list[str] = []
    quote: str | None = None
    at_command, skip_next = True, False
    index, size = 0, len(region)

    def flush() -> None:
        nonlocal current, at_command, skip_next
        token = "".join(current)
        current = []
        if not token:
            return
        if skip_next:
            skip_next = False
            return
        if not at_command:
            return
        if token in SHELL_KEYWORDS or PREFIX_ASSIGNMENT.match(token):
            return
        at_command = False
        if token in SHELL_BUILTINS or re.fullmatch(r"[0-9]+", token):
            return
        if "$" in token or "*" in token or "?" in token:
            return
        if token not in found:
            found.append(token)

    while index < size:
        character = region[index]
        if quote is not None:
            if character == quote:
                quote = None
            elif quote == '"' and character == "\\":
                index += 1
            current.append(character)
            index += 1
            continue
        if character in "'\"":
            quote = character
            current.append(character)
            index += 1
            continue
        if character == "\\":
            index += 2
            continue
        if character in "<>":
            flush()
            skip_next = True
            index += 1
            continue
        if character == "\n" or character in ";|&(){}`":
            flush()
            at_command, skip_next = True, False
            index += 1
            continue
        if character.isspace():
            flush()
            index += 1
            continue
        current.append(character)
        index += 1
    flush()


def command_words(block: str) -> list[str]:
    """Every word this block would invoke as a command. Over-collection is
    safe (an unused stub) and under-collection is not (an unmodelled
    command), and the harness reports the second from the other side."""
    found: list[str] = []
    for region in _shell_regions(_uncommented(block)):
        _scan_command_words(region, found)
    return found


def referenced_variables(block: str) -> list[str]:
    named = set(VARIABLE_BRACED.findall(block)) | set(VARIABLE_BARE.findall(block))
    return sorted(named - set(VARIABLE_WITH_DEFAULT.findall(block)))


def _quote(text: str) -> str:
    return "'" + text.replace("'", "'\\''") + "'"


def stub_preamble(
    words: list[str],
    failing: set[str] | None,
    failure_log: Path,
    any_failure_log: Path,
    unmodelled_log: Path,
    marker: Path,
    invocation_log: Path | None = None,
) -> str:
    """One shell function per command word, of known exit status.

    Written flat rather than through a helper: bash does not inherit an ERR
    trap into a nested frame without `set -E`, and written nested a `trap
    'exit 0' ERR` was not caught. A failing stub logs to `failure_log` only
    when it ran in the top-level shell (the pid test keeps `echo "$(cmd)"`
    exempt) and to `any_failure_log` always, which is what sees a
    backgrounded failure.
    """
    assert HARNESS_SHELL, "no bash on PATH: the executed rules cannot run"
    lines = [
        "command_not_found_handle() { printf '%s\\n' \"$1\" >> " + _quote(str(unmodelled_log)) + "; return 127; }",
        "readonly PATH",
    ]
    for word in words:
        status = 1 if (failing is None or word in failing) else 0
        body = ["%s() {" % word]
        if invocation_log is not None:
            # What was invoked, with its arguments, and only from the TOP-LEVEL
            # shell — the same pid test the failure log uses, so a word inside
            # `echo "$(cmd)"` is not counted as the step having run it. This is
            # how `: python scripts/check_test_results.py x` is told apart from
            # actually running the gate: under `:` the word `python` is an
            # ARGUMENT and no stub is ever entered.
            body.append('  __INVOKE_PID="$( exec %s -c \'echo $PPID\' )"' % _quote(HARNESS_SHELL))
            body.append(
                '  if [ "$__INVOKE_PID" = "$$" ]; then { printf \'%s\' '
                + _quote(word)
                + '; printf \' %s\' "$@"; printf \'\\n\'; } >> '
                + _quote(str(invocation_log)) + "; fi"
            )
        if status:
            body.append("  printf '%s\\n' " + _quote(word) + " >> " + _quote(str(any_failure_log)))
            body.append('  __SWALLOW_PID="$( exec %s -c \'echo $PPID\' )"' % _quote(HARNESS_SHELL))
            body.append(
                '  if [ "$__SWALLOW_PID" = "$$" ]; then printf \'%s\\n\' '
                + _quote(word) + " >> " + _quote(str(failure_log)) + "; fi"
            )
        body.append("  printf 'stub:%s\\n' " + _quote(word))
        body.append("  return %d" % status)
        body.append("}")
        lines.append("\n".join(body))
    lines.append(": > %s" % _quote(str(marker)))
    return "\n".join(lines) + "\n"


class BlockRun(NamedTuple):
    exit_code: int
    top_level_failures: list[str]
    unmodelled: list[str]
    stderr: str
    any_failures: list[str]
    #: (command word, arguments) for every TOP-LEVEL invocation, when the run
    #: asked for them. Empty otherwise; the recording costs a subshell per
    #: call and only the gate rule needs it.
    invocations: tuple[tuple[str, tuple[str, ...]], ...] = ()


def run_block_under_stubs(
    block: str,
    failing: set[str] | None,
    sandbox: Path,
    *,
    present_dirs: tuple[str, ...] = (),
    record_invocations: bool = False,
    environment: dict[str, str] | None = None,
) -> BlockRun:
    """Execute one run block with every command replaced by a stub.

    `failing` is the set of command words whose stub returns 1; `None` means
    all of them; an empty set means none. Nothing real executes: PATH is an
    empty directory inside the sandbox, the working directory is the sandbox,
    and the environment is built from scratch. `present_dirs` are created in
    the sandbox first, for rules that need a directory to exist. `environment`
    adds variables the block reads under a `:-` default, which the harness
    otherwise leaves unset; it may not name PATH.

    A `:` is appended after the block. Without it a block that ends in a
    failing command exits non-zero whatever it did with the failure, so `set
    +e` would read as clean. With it the question is the right one: once a
    top-level command has failed, this block must not reach its end.
    """
    assert HARNESS_SHELL, "no bash on PATH: the executed rules cannot run"
    sandbox = Path(sandbox)
    failure_log = sandbox / "top_level_failures.txt"
    any_failure_log = sandbox / "any_failures.txt"
    unmodelled_log = sandbox / "unmodelled_commands.txt"
    invocation_log = sandbox / "invocations.txt"
    marker = sandbox / "preamble_completed"
    for log in (failure_log, any_failure_log, unmodelled_log, invocation_log):
        log.write_text("", encoding="utf-8")
    if marker.exists():
        marker.unlink()
    empty_path_dir = sandbox / "empty-path"
    empty_path_dir.mkdir(exist_ok=True)
    for name in present_dirs:
        (sandbox / name).mkdir(parents=True, exist_ok=True)

    words = command_words(block)
    unstubbable = [w for w in words if not STUB_SAFE_NAME.match(w)]
    preamble = stub_preamble(
        [w for w in words if STUB_SAFE_NAME.match(w)], failing,
        failure_log, any_failure_log, unmodelled_log, marker,
        invocation_log if record_invocations else None,
    )
    parsed = subprocess.run([HARNESS_SHELL, "-n"], input=preamble, capture_output=True, text=True)
    if parsed.returncode != 0:
        raise RuntimeError(f"the stub preamble does not parse: {parsed.stderr}")

    script = sandbox / "run_block.sh"
    script.write_text(preamble + block + "\n:\n", encoding="utf-8")
    environment_override = environment
    environment = {
        "PATH": str(empty_path_dir),
        "LC_ALL": "C",
        "HOME": str(sandbox),
        "GITHUB_WORKSPACE": str(sandbox),
        "RUNNER_TEMP": str(sandbox),
    }
    for name in RUNNER_FILE_VARIABLES:
        target = sandbox / name.lower()
        target.write_text("", encoding="utf-8")
        environment[name] = str(target)
    for name, value in (environment_override or {}).items():
        assert name != "PATH", "a block under stubs runs with an empty PATH and nothing else"
        environment[name] = value
    for name in referenced_variables(block):
        environment.setdefault(name, "__harness__")

    completed = subprocess.run(
        [HARNESS_SHELL, "-e", str(script)], cwd=sandbox, env=environment,
        capture_output=True, text=True, timeout=60,
    )
    if not marker.exists():
        raise RuntimeError(f"the stub preamble did not run to completion: {completed.stderr}")
    unmodelled = sorted(
        set(unstubbable)
        | set(unmodelled_log.read_text(encoding="utf-8").split())
        | set(COMMAND_NOT_FOUND.findall(completed.stderr))
    )
    invocations: list[tuple[str, tuple[str, ...]]] = []
    for line in invocation_log.read_text(encoding="utf-8").splitlines():
        parts = line.split()
        if parts:
            invocations.append((parts[0], tuple(parts[1:])))
    return BlockRun(
        completed.returncode,
        failure_log.read_text(encoding="utf-8").split(),
        unmodelled,
        completed.stderr,
        any_failure_log.read_text(encoding="utf-8").split(),
        tuple(invocations),
    )


def swallow_findings(block: str) -> list[str]:
    """Run the block under every single-failure configuration; report swallows.

    Every command failing, then each command failing alone: with everything
    failing a block stops at its first gate and a swallow further down is
    never reached. A block carrying a background operator is judged on the
    second failure log as well.
    """
    findings: list[str] = []
    words = command_words(block)
    backgrounded = [
        line for line in commands(block)
        if BACKGROUND.search(without_quoted_spans(line)) or ASYNC_LAUNCHER.search(without_quoted_spans(line))
    ]
    with tempfile.TemporaryDirectory() as directory:
        sandbox = Path(directory)
        for failing in [None] + [{word} for word in words]:
            result = run_block_under_stubs(block, failing, sandbox)
            label = "every command failing" if failing is None else "only %s failing" % ", ".join(sorted(failing))
            if result.unmodelled:
                findings.append(
                    f"with {label}, {result.unmodelled} reached the shell with no stub "
                    "behind it, so this block was never modelled. A gate that could not "
                    "run the thing has not cleared it."
                )
                continue
            if result.exit_code == 0 and result.top_level_failures:
                findings.append(
                    f"with {label}, {sorted(set(result.top_level_failures))} failed and "
                    "the block still exited 0. In CI that is a green step over a failed command."
                )
                continue
            if result.exit_code == 0 and backgrounded and result.any_failures:
                findings.append(
                    f"with {label}, {sorted(set(result.any_failures))} failed and the "
                    f"block still exited 0 while running {backgrounded} in the background."
                )
    return findings


def without_quoted_spans(line: str) -> str:
    """The line with every quoted span replaced by spaces of the same width,
    so `echo 'set +e'` is not a disabled errexit and `echo "exit 1"` is not
    an exit."""
    text: list[str] = []
    index, size = 0, len(line)
    while index < size:
        character = line[index]
        if character == "\\":
            text.append(" ")
            index += 2
            continue
        if character in "'\"":
            cursor = index + 1
            while cursor < size:
                if character == '"' and line[cursor] == "\\":
                    cursor += 2
                    continue
                if line[cursor] == character:
                    break
                cursor += 1
            text.append(" " * (min(cursor, size - 1) - index + 1))
            index = cursor + 1
            continue
        text.append(character)
        index += 1
    return "".join(text)


def _top_level_pieces(line: str) -> list[list[str]]:
    blanked = without_quoted_spans(line)
    segments: list[list[str]] = []
    chunks: list[str] = []
    current: list[str] = []
    depth = 0
    index, size = 0, len(blanked)
    while index < size:
        character = blanked[index]
        if character in "({":
            depth += 1
        elif character in ")}":
            depth = max(0, depth - 1)
        if depth == 0 and blanked.startswith("||", index):
            chunks.append("".join(current))
            current = []
            index += 2
            continue
        if depth == 0 and blanked.startswith("&&", index):
            chunks.append("".join(current))
            segments.append(chunks)
            chunks, current = [], []
            index += 2
            continue
        if depth == 0 and character == ";":
            chunks.append("".join(current))
            segments.append(chunks)
            chunks, current = [], []
            index += 1
            continue
        current.append(character)
        index += 1
    chunks.append("".join(current))
    segments.append(chunks)
    return segments


def unguarded_or_branches(line: str) -> list[str]:
    """The `||` branches on this line that do NOT end in a non-zero exit,
    evaluated per or-list: an `exit 1` belonging to another command on the
    same line, or inside a quoted string, excuses nothing."""
    branches: list[str] = []
    for chunks in _top_level_pieces(line):
        if len(chunks) < 2 or CONDITION.search(chunks[0]):
            continue
        for position in range(1, len(chunks)):
            branch = "||".join(chunks[position:])
            if not NONZERO_EXIT.search(branch):
                branches.append(branch.strip())
    return branches


def pytest_arguments(line: str) -> list[str]:
    found = re.search(r"\bpytest\b", line)
    if found is None:
        return []
    return tokens(line[found.end():])


def pytest_lines(document: Any) -> Iterator[tuple[str, str]]:
    for name, block in run_blocks(document):
        for line in commands(block):
            if re.search(r"\bpytest\b", line):
                yield name, line


def gate_lines(document: Any) -> Iterator[tuple[str, str]]:
    for name, block in run_blocks(document):
        for line in commands(block):
            if GATE_SCRIPT in line:
                yield name, line


def same_path(text: str) -> str:
    return BRACED_VARIABLE.sub(r"$\1", text.strip())


def arguments_after(line: str, marker: str) -> list[str]:
    position = line.find(marker)
    if position < 0:
        return []
    tail = line[position + len(marker):]
    cut: list[str] = []
    quote: str | None = None
    for character in tail:
        if quote is not None:
            if character == quote:
                quote = None
            cut.append(character)
            continue
        if character in "'\"":
            quote = character
            cut.append(character)
            continue
        if character in COMMAND_TERMINATORS:
            break
        cut.append(character)
    arguments: list[str] = []
    for token in tokens("".join(cut)):
        if token in SHELL_OPERATOR_TOKENS:
            break
        arguments.append(token)
    return arguments


def junit_paths_on(line: str) -> list[str]:
    arguments = pytest_arguments(line)
    found: list[str] = []
    index = 0
    while index < len(arguments):
        head, _, tail = arguments[index].partition("=")
        if head in JUNIT_FLAGS:
            if tail:
                found.append(same_path(tail))
            elif index + 1 < len(arguments) and not arguments[index + 1].startswith("-"):
                found.append(same_path(arguments[index + 1]))
                index += 1
            else:
                found.append("")
        index += 1
    return found


def gate_path_on(line: str) -> str:
    for argument in arguments_after(line, GATE_SCRIPT):
        if not argument.startswith("-"):
            return same_path(argument)
    return ""


def steps_running(document: Any, marker: str) -> list[dict]:
    """Every STEP whose run block mentions `marker`, as the step mapping.

    `run_blocks` yields the text and loses the step, and a rule about a
    step's `env:` needs the step.
    """
    found: list[dict] = []
    for job in jobs_of(document).values():
        for step in steps_of(job):
            command = step.get("run")
            if isinstance(command, str) and any(re.search(marker, line) for line in commands(command)):
                found.append(step)
    return found


def tracked_paths() -> set[str]:
    """Every path `git ls-files` reports, for the rules that must know whether
    a path names a file the next clone will have."""
    result = subprocess.run(
        ["git", "ls-files", "-z"], cwd=PROJECT_ROOT, capture_output=True, check=True
    )
    return {item for item in result.stdout.decode("utf-8").split("\0") if item}


def junit_paths_written(document: Any) -> set[str]:
    return {p for _, line in pytest_lines(document) for p in junit_paths_on(line)}


def junit_paths_gated(document: Any) -> set[str]:
    return {gate_path_on(line) for _, line in gate_lines(document)}


def _condition(node: dict) -> str | None:
    """The `if:` as written, unwrapped from `${{ }}`. YAML parses `if: false`
    to the BOOLEAN False, so this stringifies before comparing."""
    if "if" not in node:
        return None
    raw = str(node["if"]).strip()
    if raw.startswith("${{") and raw.endswith("}}"):
        raw = raw[3:-2].strip()
    return raw


def jobs_reporting(paths: list[Path], check: str) -> list[tuple[str, str, dict]]:
    """Every job across `paths` whose `name:` is the check context `check`.

    GitHub reports a check under the JOB's `name:`, and nothing scopes that
    name to a file. So "exactly one job carries this name" is a question
    about the WHOLE corpus, and asking it inside one file answers a different
    question: `check_the_policy_gate_runs_unconditionally` used to count the
    jobs named `Policy Gate` in `policy-gate.yml` alone, which any other
    workflow could satisfy while publishing a second, green, empty check
    under the same context.
    """
    found: list[tuple[str, str, dict]] = []
    for path in paths:
        document = load(path)
        for job_id, job in jobs_of(document).items():
            if job.get("name") == check:
                found.append((path.name, job_id, job))
    return found


def sole_reporter_of(paths: list[Path], check: str) -> tuple[str, str, dict]:
    """The ONE job across `paths` that publishes the check context `check`.

    Raises `AssertionError` at zero — a context no job reports stays pending
    forever, which reads as nothing to merge over — and at two, where the
    context is ambiguous and the green one is as likely to be the one a
    reviewer reads. This is the whole of the "held unique" claim, and it is
    one function so that the rule guarding the real corpus and the test that
    proves the rule fires are asking the same question of the same code.
    """
    found = jobs_reporting(paths, check)
    assert len(found) == 1, (
        f"{len(found)} jobs report under {check!r} ({[(f, j) for f, j, _ in found]}) "
        f"across {[path.name for path in paths]}. A check context is a job `name:` "
        "and nothing scopes it to a file: zero leaves the context reporting nothing, "
        "and two publishes a second tick under a name this repository promises."
    )
    return found[0]


def required_check_jobs(paths: list[Path]) -> list[tuple[str, str, dict]]:
    """Every job across `paths` whose `name:` is the required check context."""
    return jobs_reporting(paths, REQUIRED_CHECK)


def missing_subjects(paths: list[Path]) -> list[str]:
    """Which of the things the loop-shaped rules iterate over are absent from
    the whole corpus. A loop over nothing passes."""
    found = {"pytest": 0, "gate": 0, "checkout": 0, "python-version": 0, "upload": 0, "required-check": 0, "timeout-minutes": 0}
    for path in paths:
        document = load(path)
        found["pytest"] += sum(1 for _ in pytest_lines(document))
        found["gate"] += sum(1 for _ in gate_lines(document))
        found["checkout"] += sum(1 for _ in steps_using(document, "actions/checkout"))
        found["upload"] += sum(1 for _ in steps_using(document, "actions/upload-artifact"))
        found["python-version"] += sum(1 for m in mappings(document) if "python-version" in m)
        found["timeout-minutes"] += sum(1 for job in jobs_of(document).values() if "timeout-minutes" in job)
    found["required-check"] += len(required_check_jobs(paths))
    return sorted(subject for subject, count in found.items() if count == 0)


# --------------------------------------------------------------------------
# The corpus rules: every workflow.
# --------------------------------------------------------------------------


def check_parses_and_declares_a_trigger(path: Path) -> None:
    document = load(path)
    assert isinstance(document, dict), f"{path.name} did not parse to a mapping"
    assert triggers(document), f"{path.name} declares no `on:` trigger; a workflow that never runs reports nothing"


def check_no_trigger_is_path_filtered(path: Path) -> None:
    trigger = triggers(load(path))
    if not isinstance(trigger, dict):
        return
    for event, config in trigger.items():
        if not isinstance(config, dict):
            continue
        for key in ("paths", "paths-ignore"):
            assert key not in config, (
                f"{path.name}: `{event}` carries a `{key}:` filter. A path-filtered "
                "required check stays pending instead of passing, and the change that "
                "breaks a guard rarely touches the guard's own file."
            )


def check_permissions_are_declared_and_writers_are_the_closed_set(path: Path) -> None:
    """`permissions:` at the top, parsed; `contents: write` anywhere in the
    tree only in a declared writer."""
    document = load(path)
    assert isinstance(document, dict) and "permissions" in document, (
        f"{path.name} declares no top-level `permissions:`, so it inherits the "
        "repository default, which is not necessarily read."
    )
    writes = [
        m for m in mappings(document)
        if isinstance(m.get("permissions"), dict) and m["permissions"].get("contents") == "write"
    ]
    writes += [m for m in mappings(document) if m.get("permissions") == "write-all"]
    if path.name in WRITERS:
        assert writes, f"{path.name} is a declared writer and holds no `contents: write`"
    else:
        assert not writes, (
            f"{path.name} holds `contents: write` and is not in WRITERS. GitHub cannot "
            "scope that permission to a ref, so this is an undeclared way to write main."
        )


def check_git_pushes_target_the_declared_ref_and_never_force(path: Path) -> None:
    """Every `git push`, wherever on the line, from the tokens rather than a
    line-anchored regex: `cd x && git push` and `git  push` are pushes."""
    expected = WRITERS.get(path.name, "")
    for name, block in run_blocks(load(path)):
        for line in commands(block):
            for command in simple_commands(line):
                if len(command) < 2 or command[0] != "git" or command[1] != "push":
                    continue
                assert path.name in WRITERS, f"{path.name}: step {name!r} pushes and is not a declared writer: {line!r}"
                rest = command[2:]
                for token in rest:
                    assert token not in {"--force", "-f", "--force-with-lease"} and not token.startswith("--force"), (
                        f"{path.name}: step {name!r} force-pushes: {line!r}"
                    )
                    assert not token.startswith("+"), f"{path.name}: step {name!r} force-pushes via a `+` refspec: {line!r}"
                refspecs = [t for t in rest if not t.startswith("-")]
                assert len(refspecs) >= 2, (
                    f"{path.name}: step {name!r} pushes with no explicit refspec: {line!r}. "
                    "A push that lets git choose the destination is a push whose destination "
                    "this file cannot check."
                )
                for refspec in refspecs[1:]:
                    assert refspec.endswith(f":{expected}"), (
                        f"{path.name}: step {name!r} may push only to {expected}: {line!r}"
                    )


def check_no_workflow_stages_a_working_tree_wholesale(path: Path) -> None:
    """`git add` at any position on any line. The card feed is built with
    plumbing — hash-object, mktree, commit-tree — so only files named one at
    a time can ever be published."""
    for name, block in run_blocks(load(path)):
        for line in commands(block):
            for command in simple_commands(line):
                if len(command) >= 2 and command[0] == "git" and command[1] == "add":
                    assert "--dry-run" in command or "-n" in command, (
                        f"{path.name}: step {name!r} runs `git add`: {line!r}. The working "
                        "tree at publish time holds staged prices and possibly a .env."
                    )


def check_the_secrets_context_reaches_only_an_env_mapping(path: Path) -> None:
    """The secrets context, parsed: it may be the value of a key inside an
    `env:` mapping and nothing else — never inside a `run:`, a `with:`, or a
    name. Every accessor spelling, any casing, and `${{ secrets }}` whole."""
    document = load(path)

    def accesses(value: object) -> bool:
        if not isinstance(value, str):
            return False
        if SECRET_REFERENCE.search(value):
            return True
        return any(SECRETS_WORD.search(e.group(0)) for e in GITHUB_EXPRESSION.finditer(value))

    def walk(node: object, under_env: bool, where: str) -> None:
        if isinstance(node, dict):
            declared = [k for k in node if str(k).strip().lower() == "secrets"]
            assert not declared, (
                f"{path.name}: a `secrets:` key at {where}. `secrets: inherit` hands over "
                "every secret in the repository; an explicit block hands over the named ones."
            )
            for key, value in node.items():
                if isinstance(value, (dict, list)):
                    walk(value, str(key) == "env", f"{where}.{key}")
                elif accesses(value):
                    assert under_env, (
                        f"{path.name}: the secrets context is interpolated outside an "
                        f"`env:` mapping at {where}.{key}. The value must reach a process "
                        "through the environment, never a command line or an input."
                    )
                elif accesses(str(key)):
                    raise AssertionError(f"{path.name}: the secrets context in a KEY at {where}")
        elif isinstance(node, list):
            for i, item in enumerate(node):
                walk(item, False, f"{where}[{i}]")

    walk(document, False, path.stem)
    # And the raw text of every run block, comments included: a commented-out
    # `${{ secrets.X }}` inside a script is one uncomment away from live.
    for name, block in run_blocks(document):
        assert not accesses(block), f"{path.name}: step {name!r} references the secrets context inside its run block"


def check_the_credential_is_never_spelled_onto_a_command_line(path: Path) -> None:
    """`$CBB_ODDS_API_KEY` as an argument to anything. A textual rule and
    labelled as one: it reads the joined logical lines of each run block and
    allows exactly the presence test (`-z "$X"`) and the name inside a
    message."""
    for name, block in run_blocks(load(path)):
        for line in commands(block):
            for credential in CREDENTIAL_NAMES:
                if credential not in line:
                    continue
                stripped = re.sub(r'-z\s+"\$\{?%s(:-)?\}?"' % credential, "", line)
                stripped = re.sub(r'-n\s+"\$\{?%s(:-)?\}?"' % credential, "", stripped)
                assert not re.search(r"\$\{?" + credential, stripped), (
                    f"{path.name}: step {name!r} dereferences {credential} in a shell line: {line!r}"
                )


def check_credit_spending_workflows_carry_no_cron(path: Path) -> None:
    if path.name not in NO_CRON_WORKFLOWS:
        return
    assert trigger_config(load(path), "schedule") is False, (
        f"{path.name} carries a cron. The probe answers its question once per sport "
        "and the purchase is a one-way spend; neither repeats."
    )


def check_every_script_a_workflow_runs_exists(path: Path) -> None:
    referenced = set()
    for _, block in run_blocks(load(path)):
        for line in commands(block):
            referenced.update(re.findall(r"scripts/[A-Za-z0-9_]+\.py", line))
    missing = sorted(s for s in referenced if not (PROJECT_ROOT / s).is_file())
    assert not missing, f"{path.name} names scripts that do not exist: {missing}"


def check_job_timeouts_are_within_githubs_ceiling(path: Path) -> None:
    """Every `timeout-minutes` is a positive integer no larger than the
    ceiling GitHub enforces. An absent one is GitHub's default (the ceiling
    itself) and is allowed."""
    for job_id, job in jobs_of(load(path)).items():
        if "timeout-minutes" not in job:
            continue
        declared = job["timeout-minutes"]
        assert isinstance(declared, int) and not isinstance(declared, bool) and declared > 0, (
            f"{path.name}: job {job_id!r} declares `timeout-minutes: {declared!r}`, which is not a positive integer"
        )
        assert declared <= GITHUB_JOB_TIMEOUT_CEILING_MINUTES, (
            f"{path.name}: job {job_id!r} declares `timeout-minutes: {declared}`; GitHub caps a job at "
            f"{GITHUB_JOB_TIMEOUT_CEILING_MINUTES} and applies the cap silently, so this line promises "
            "time the run will never get"
        )


def check_python_version_is_pinned_to_an_exact_minor(path: Path) -> None:
    for mapping in mappings(load(path)):
        version = mapping.get("python-version")
        if version is None:
            continue
        assert isinstance(version, str), (
            f"{path.name}: python-version {version!r} is not a string. Unquoted 3.10 "
            "parses as the float 3.1."
        )
        assert re.fullmatch(r"\d+\.\d+", version), f"{path.name}: python-version {version!r} is not an exact X.Y pin."


CORPUS_CHECKS: dict[str, Callable[[Path], None]] = {
    "parses_and_declares_a_trigger": check_parses_and_declares_a_trigger,
    "no_trigger_is_path_filtered": check_no_trigger_is_path_filtered,
    "permissions_are_declared_and_writers_are_the_closed_set": check_permissions_are_declared_and_writers_are_the_closed_set,
    "git_pushes_target_the_declared_ref_and_never_force": check_git_pushes_target_the_declared_ref_and_never_force,
    "no_workflow_stages_a_working_tree_wholesale": check_no_workflow_stages_a_working_tree_wholesale,
    "the_secrets_context_reaches_only_an_env_mapping": check_the_secrets_context_reaches_only_an_env_mapping,
    "the_credential_is_never_spelled_onto_a_command_line": check_the_credential_is_never_spelled_onto_a_command_line,
    "credit_spending_workflows_carry_no_cron": check_credit_spending_workflows_carry_no_cron,
    "every_script_a_workflow_runs_exists": check_every_script_a_workflow_runs_exists,
    "python_version_is_pinned_to_an_exact_minor": check_python_version_is_pinned_to_an_exact_minor,
    "job_timeouts_are_within_githubs_ceiling": check_job_timeouts_are_within_githubs_ceiling,
}


# --------------------------------------------------------------------------
# The gate rules: tests.yml and ledger-guard.yml.
# --------------------------------------------------------------------------


def check_no_step_or_job_continues_on_error(path: Path) -> None:
    for mapping in mappings(load(path)):
        assert "continue-on-error" not in mapping, (
            f"{path.name}: `continue-on-error` on {mapping.get('name', 'a job')}. A step "
            "that reports success after failing is worse than no step."
        )


def check_no_gate_workflow_binds_a_credential(path: Path) -> None:
    for mapping in mappings(load(path)):
        environment = mapping.get("env")
        if not isinstance(environment, dict):
            continue
        bound = CREDENTIAL_NAMES.intersection(map(str, environment))
        assert not bound, f"{path.name}: `env:` binds {sorted(bound)}. The suite must pass with no credential in scope."


def check_permissions_are_read_only(path: Path) -> None:
    for mapping in mappings(load(path)):
        granted = mapping.get("permissions")
        if granted is None:
            continue
        rendered = " ".join(f"{k}:{v}" for k, v in granted.items()) if isinstance(granted, dict) else str(granted)
        assert "write" not in rendered, f"{path.name} grants write permission ({rendered}); a gate reads and never writes"


def check_checkout_never_persists_credentials(path: Path) -> None:
    for step in steps_using(load(path), "actions/checkout"):
        assert (step.get("with") or {}).get("persist-credentials") is False, (
            f"{path.name}: checkout does not set `persist-credentials: false`; a gate that can push can rewrite the evidence"
        )


def check_every_piped_run_block_sets_pipefail(path: Path) -> None:
    for name, block in run_blocks(load(path)):
        lines = [without_quoted_spans(l) for l in commands(block)]
        if not any(PIPELINE.search(l) for l in lines):
            continue
        assert ENABLES_PIPEFAIL.search(lines[0]), (
            f"{path.name}: step {name!r} pipes but does not open with `set -o pipefail`; "
            "the pipeline's status would be its last command's."
        )
        for line in lines:
            assert not DISABLES_PIPEFAIL.search(line), f"{path.name}: step {name!r} turns pipefail back off: {line!r}"


def check_no_run_block_swallows_a_failure(path: Path) -> None:
    """Every run block EXECUTED with its commands failing, and it must not
    exit 0. The textual nets are a cheap second net for the shapes execution
    cannot see (a subshell, a pipeline element)."""
    for name, block in run_blocks(load(path)):
        for line in commands(block):
            blanked = without_quoted_spans(line)
            assert not DISABLES_ERREXIT.search(blanked), f"{path.name}: step {name!r} turns off errexit: {line!r}"
            assert not PROCESS_SUBSTITUTION.search(blanked), f"{path.name}: step {name!r} uses process substitution: {line!r}"
            assert not BACKGROUND.search(blanked), f"{path.name}: step {name!r} backgrounds a command: {line!r}"
            assert not ASYNC_LAUNCHER.search(blanked), f"{path.name}: step {name!r} detaches a command: {line!r}"
            unguarded = unguarded_or_branches(line)
            assert not unguarded, f"{path.name}: step {name!r} swallows a failure: {line!r} -> {unguarded}"
        findings = swallow_findings(block)
        assert not findings, f"{path.name}: step {name!r} was executed under stubs and " + "; ".join(findings)


def check_the_suite_is_never_narrowed(path: Path) -> None:
    """Every argument after `pytest` is a flag, none narrows, and
    PYTEST_ADDOPTS appears in no env mapping and no run line."""
    document = load(path)
    for mapping in mappings(document):
        environment = mapping.get("env")
        if isinstance(environment, dict):
            bound = [k for k in environment if str(k).strip().upper() == PYTEST_ADDOPTS]
            assert not bound, f"{path.name}: `env:` binds {PYTEST_ADDOPTS} on {mapping.get('name', 'a job or the workflow')}"
    for name, block in run_blocks(document):
        for line in commands(block):
            assert not PYTEST_ADDOPTS_TOKEN.search(line), f"{path.name}: step {name!r} sets {PYTEST_ADDOPTS} from the shell: {line!r}"
    for name, line in pytest_lines(document):
        for argument in pytest_arguments(line):
            assert argument.startswith("-"), (
                f"{path.name}: step {name!r} passes the positional {argument!r} to pytest; a "
                "path selects a subset exactly as --ignore does"
            )
            if argument.startswith("--"):
                assert argument.split("=", 1)[0] not in NARROWING_PYTEST_LONG_FLAGS, f"{path.name}: step {name!r} narrows the suite with {argument}"
            elif argument != "-":
                narrowing = set(argument[1:].split("=", 1)[0]) & NARROWING_PYTEST_SHORT_FLAGS
                assert not narrowing, f"{path.name}: step {name!r} narrows the suite with {argument}"


def check_every_upload_fails_when_there_is_nothing_to_upload(path: Path) -> None:
    for step in steps_using(load(path), "actions/upload-artifact"):
        assert (step.get("with") or {}).get("if-no-files-found") == "error", (
            f"{path.name}: upload {step.get('name')!r} does not set `if-no-files-found: error`; "
            "an empty artifact lets 'nothing was compared' pass for a completed check"
        )


def check_the_suite_and_the_gate_are_both_present(path: Path) -> None:
    """Both ends of the evidence chain or neither, and never a delegated job."""
    document = load(path)
    for job_name, job in jobs_of(document).items():
        assert "uses" not in job, (
            f"{path.name}: job {job_name!r} delegates to {job['uses']!r}; every rule here "
            "reads run blocks and a called workflow has none here to read"
        )
    suite = [n for n, _ in pytest_lines(document)]
    gate = [n for n, _ in gate_lines(document)]
    assert bool(suite) == bool(gate), (
        f"{path.name}: the suite runs in {suite} and the gate runs in {gate}. One end of "
        f"the evidence chain is missing; pytest alone exits 0 on a skipped test."
    )


def check_the_gate_reads_the_evidence_this_run_wrote(path: Path) -> None:
    """The junit path pytest writes IS the path the gate reads, the gate is the
    tracked script, and no other line names that path."""
    document = load(path)
    written = junit_paths_written(document)
    gated = junit_paths_gated(document)
    if not written and not gated:
        return
    assert written, f"{path.name}: {GATE_SCRIPT} reads {sorted(gated)} and no pytest invocation writes a junit at all"
    assert gated, f"{path.name}: pytest writes {sorted(written)} and nothing invokes {GATE_SCRIPT}"
    assert written == gated, f"{path.name}: pytest writes {sorted(written)} and the gate reads {sorted(gated)}"
    for name, line in gate_lines(document):
        assert f"scripts/{GATE_SCRIPT}" in line, (
            f"{path.name}: step {name!r} runs a {GATE_SCRIPT} that is not the tracked "
            f"scripts/{GATE_SCRIPT}: {line!r}"
        )
    for name, block in run_blocks(document):
        for line in commands(block):
            normalised = BRACED_VARIABLE.sub(r"$\1", line)
            for junit in sorted(written):
                if not junit or junit not in normalised:
                    continue
                produced = junit_paths_on(line).count(junit)
                gated_here = int(GATE_SCRIPT in line and gate_path_on(line) == junit)
                assert produced or gated_here, (
                    f"{path.name}: step {name!r} names the junit path without producing or "
                    f"gating it: {line!r}. A step between the two can replace the evidence."
                )
                assert normalised.count(junit) <= produced + gated_here, (
                    f"{path.name}: step {name!r} names the junit path more often than it produces or gates it: {line!r}"
                )


def check_no_workflow_overrides_the_shell(path: Path) -> None:
    for mapping in mappings(load(path)):
        if "shell" not in mapping:
            continue
        declared = mapping["shell"]
        assert isinstance(declared, str) and declared in SAFE_SHELLS, (
            f"{path.name}: `shell: {declared!r}` on {mapping.get('name', 'a step, a job default or the workflow')}. "
            "`bash {0}` drops the errexit every executed rule assumes."
        )


def check_no_condition_disables_the_chain(path: Path) -> None:
    """A step that is present but never runs is a step that is gone. Only
    `always()` is permitted on a chain step, and no `if:` at all on its job."""
    document = load(path)
    for job_name, job in jobs_of(document).items():
        chain = [s for s in steps_of(job) if isinstance(s.get("run"), str) and ("pytest" in s["run"] or GATE_SCRIPT in s["run"] or LEDGER_SCRIPT in s["run"])]
        if not chain:
            continue
        assert _condition(job) is None, f"{path.name}: job {job_name!r} carries `if: {_condition(job)}` and contains the chain"
        for step in chain:
            condition = _condition(step)
            assert condition is None or condition == PERMITTED_CHAIN_CONDITION, (
                f"{path.name}: a chain step carries `if: {condition}`; only `{PERMITTED_CHAIN_CONDITION}` is permitted"
            )


def check_the_byte_compile_step_fails_on_a_missing_directory(path: Path) -> None:
    """`compileall` exits 0 on a path that does not exist, so the block has to
    be the thing that notices. Executed: every stub SUCCEEDING, in a sandbox
    with no `src/`, the block must exit non-zero; with the directories
    present it must exit zero; and `-f` must be passed, or a stale .pyc from
    the cache masks a module that no longer compiles."""
    document = load(path)
    blocks = [(n, b) for n, b in run_blocks(document) if any("compileall" in l for l in commands(b))]
    if path.name == TESTS_WORKFLOW:
        assert blocks, f"{path.name} has no byte-compile step"
    for name, block in blocks:
        directories: list[str] = []
        for line in commands(block):
            if "compileall" not in line:
                continue
            arguments = arguments_after(line, "compileall")
            assert "-f" in arguments, f"{path.name}: step {name!r} runs compileall without -f: {line!r}"
            directories += [a for a in arguments if not a.startswith("-")]
        assert directories, f"{path.name}: step {name!r} runs compileall over no directory"
        with tempfile.TemporaryDirectory() as directory:
            absent = run_block_under_stubs(block, set(), Path(directory))
            assert absent.unmodelled == [], f"{path.name}: step {name!r} could not be modelled: {absent.unmodelled}"
            assert absent.exit_code != 0, (
                f"{path.name}: step {name!r} exits 0 with {directories} absent. compileall "
                "reports nothing for a path that is not there, so the block must assert "
                "each directory exists before compiling it."
            )
        with tempfile.TemporaryDirectory() as directory:
            present = run_block_under_stubs(block, set(), Path(directory), present_dirs=tuple(directories))
            assert present.exit_code == 0, f"{path.name}: step {name!r} fails even with {directories} present; a step that always fails gets deleted"


def check_the_required_check_is_pinned(path: Path) -> None:
    """The job branch protection would gate on, pinned property by property.

    Exactly one job in the whole corpus carries `name: Tests`, it is in
    tests.yml, it is not delegated, it carries no `if:`, no `needs:`, no
    `continue-on-error`, no `strategy:` (a matrix renames the context), runs
    on a Linux runner (the executed rules model bash), and its pytest and
    gate steps carry no `shell:`, no `working-directory:`, no condition but
    `always()`. The workflow fires on pull_request with no branches or paths
    filter, and on push.

    `needs:` IS `if: false` REWORDED, and it is one line. A required job with
    `needs: prep`, where `prep` carries `if: false` or simply fails, does not
    run — and GitHub's own troubleshooting documentation says a required
    check SKIPPED BY A CONDITION is reported as **Success**. (A check skipped
    by a PATH filter stays pending, which is why `no_trigger_is_path_filtered`
    is a different rule with a different reason.) So `needs` is refused on the
    required job outright, and no OTHER job in this file may carry an `if:` at
    all: a conditional job that nothing depends on is harmless today and is
    one word — a `needs:` — away from disabling the check.
    """
    if path.name != TESTS_WORKFLOW:
        return
    document = load(path)
    assert document.get("name") == REQUIRED_CHECK, f"{path.name} is not named {REQUIRED_CHECK!r}"
    everywhere = required_check_jobs(WORKFLOW_FILES if path.parent == WORKFLOWS_DIR else [path])
    assert len(everywhere) == 1, (
        f"{len(everywhere)} jobs carry name: {REQUIRED_CHECK!r} ({[(f, j) for f, j, _ in everywhere]}). "
        "Exactly one job may report the required check; zero leaves it pending forever "
        "and two makes the context ambiguous."
    )
    assert everywhere[0][0] == path.name, f"the required check lives in {everywhere[0][0]}, not {path.name}"
    job = everywhere[0][2]
    assert "uses" not in job, "the required check delegates to a reusable workflow"
    assert "strategy" not in job, "the required check runs a matrix; the context becomes `Tests (…)` and the protected name never reports"
    assert "if" not in job, f"the required check carries `if: {_condition(job)}`"
    assert "needs" not in job, (
        f"the required check carries `needs: {job.get('needs')!r}`. A job it waits on "
        "can be skipped by its own `if:` or fail, and GitHub reports a required check "
        "skipped by a condition as Success. One line, and the gate is gone."
    )
    conditional = {
        job_id: _condition(other)
        for job_id, other in jobs_of(document).items()
        if other is not job and _condition(other) is not None
    }
    assert not conditional, (
        f"{path.name}: {conditional} carry an `if:`. Only the required job runs here, "
        "and a conditional job beside it is one `needs:` away from skipping the check "
        "into a green tick."
    )
    assert "continue-on-error" not in job, "the required check continues on error"
    assert isinstance(job.get("runs-on"), str) and LINUX_RUNNER.match(job["runs-on"]), (
        f"the required check runs on {job.get('runs-on')!r}; the executed rules model `bash -e`, which is Linux's default and not Windows'"
    )
    defaults = (job.get("defaults") or {}).get("run") or {}
    assert "shell" not in defaults and "working-directory" not in defaults, "the required check's job defaults change the shell or directory"
    top_defaults = (document.get("defaults") or {}).get("run") or {}
    assert "shell" not in top_defaults and "working-directory" not in top_defaults, "workflow defaults change the shell or directory"
    steps = steps_of(job)
    suite_steps = [s for s in steps if isinstance(s.get("run"), str) and re.search(r"\bpytest\b", s["run"])]
    gate_steps = [s for s in steps if isinstance(s.get("run"), str) and GATE_SCRIPT in s["run"]]
    assert suite_steps, "the required check has no step that runs pytest"
    assert gate_steps, f"the required check has no step that runs {GATE_SCRIPT}"
    for step in suite_steps + gate_steps:
        assert "continue-on-error" not in step, f"chain step {step.get('name')!r} continues on error"
        assert "shell" not in step, f"chain step {step.get('name')!r} overrides the shell"
        assert "working-directory" not in step, f"chain step {step.get('name')!r} moves the working directory; a smaller tree is a smaller suite"
        condition = _condition(step)
        assert condition is None or condition == PERMITTED_CHAIN_CONDITION, f"chain step {step.get('name')!r} carries `if: {condition}`"
    for step in suite_steps:
        assert _condition(step) is None, f"the suite step carries `if: {_condition(step)}`; the suite runs unconditionally"
    pull_request = trigger_config(document, "pull_request")
    assert pull_request is not False, f"{path.name} does not fire on pull_request, so no PR is ever checked"
    if isinstance(pull_request, dict):
        for key in ("branches", "branches-ignore", "paths", "paths-ignore", "types"):
            assert key not in pull_request, f"{path.name}: pull_request carries `{key}:`; a filtered required check does not report on the PRs it filters out"
    assert trigger_config(document, "push") is not False, f"{path.name} does not fire on push"


def check_the_policy_gate_runs_unconditionally(path: Path) -> None:
    """Nothing may stand between a pull request and this gate's verdict.

    GitHub reports a check SKIPPED BY A CONDITION as **Success** — the same
    fact `check_the_required_check_is_pinned` was written for, and the policy
    gate had none of that protection. Measured against this rule's absence,
    every one of these left the whole suite green and the gate never running:

      * `if: false` on the job that reports the check;
      * `if: ${{ false }}` on the step that runs the receipt checker, which
        leaves the JOB green and the verdict unwritten — worse than a skipped
        job, because the check reports Success on its own;
      * `if: github.event_name == 'workflow_dispatch'` on the job, which is a
        gate that runs only when somebody asks for it;
      * `needs: prep` on the job with a `prep` that carries `if: false`, or
        that simply fails: `needs:` is `if: false` reworded and it is one
        line.

    So: exactly one job carries the gate's name, and it carries no `if:`, no
    `needs:`, no `strategy:` (a matrix renames the reported context to
    `Policy Gate (…)`, which is the pinned name reporting under a name
    nothing promises), no `uses:` and no `continue-on-error`. No step in it
    carries an `if:` at all — not even `always()`, which is a condition
    somebody can edit later. And no OTHER job in the file carries an `if:`,
    because a conditional neighbour is harmless only until a `needs:` points
    at it.

    "Exactly one job" is asked of the WHOLE CORPUS, the way
    `check_the_required_check_is_pinned` asks it, and this rule used to ask
    it of `policy-gate.yml` alone. A check context is a job `name:` and
    nothing scopes it to a file: any other workflow could carry `name: Policy
    Gate` on a job that verifies nothing, publish a second green check under
    the context five sentences in this repository promise, and leave every
    rule in this file passing. Reading a copy on disk under its own name (the
    mutation cases below) still asks the question of that file alone, because
    there is no corpus around it.
    """
    if path.name != POLICY_GATE_WORKFLOW:
        return
    document = load(path)
    all_jobs = jobs_of(document)
    corpus = WORKFLOW_FILES if path.parent == WORKFLOWS_DIR else [path]
    where, job_id, _ = sole_reporter_of(corpus, POLICY_GATE_CHECK)
    assert where == path.name, (
        f"the job reporting {POLICY_GATE_CHECK!r} lives in {where}, not "
        f"{path.name}; the gate's rules are applied to this file and the check is "
        "published by another"
    )
    # `sole_reporter_of` re-reads the corpus; the properties below are pinned on
    # this file's own parse of that job.
    job = all_jobs[job_id]
    assert "if" not in job, (
        f"{path.name}: the job reporting {POLICY_GATE_CHECK!r} carries "
        f"`if: {_condition(job)}`. A check skipped by a condition is reported as "
        "Success, so this one line is a gate that never runs and a green tick."
    )
    assert "needs" not in job, (
        f"{path.name}: the job reporting {POLICY_GATE_CHECK!r} carries "
        f"`needs: {job.get('needs')!r}`. A job it waits on can be skipped by its "
        "own `if:` or simply fail, and the gate is then skipped into Success."
    )
    assert "strategy" not in job, (
        f"{path.name}: the job reporting {POLICY_GATE_CHECK!r} runs a matrix; the "
        f"context becomes `{POLICY_GATE_CHECK} (…)` and the name five sentences "
        "in this repository promise never reports."
    )
    assert "uses" not in job, (
        f"{path.name}: the job reporting {POLICY_GATE_CHECK!r} delegates to a "
        "reusable workflow, whose steps and conditions are not in this file"
    )
    assert "continue-on-error" not in job, (
        f"{path.name}: the job reporting {POLICY_GATE_CHECK!r} continues on error, "
        "so the verdict it computes is not the verdict it reports"
    )
    for step in steps_of(job):
        assert _condition(step) is None, (
            f"{path.name}: the step {step.get('name')!r} in the gate's job carries "
            f"`if: {_condition(step)}`. A false condition on the verifying step "
            "leaves the JOB green with nothing verified, which reports Success "
            "without even being skipped."
        )
    conditional = {
        other_id: _condition(other)
        for other_id, other in all_jobs.items()
        if other_id != job_id and _condition(other) is not None
    }
    assert not conditional, (
        f"{path.name}: {conditional} carry an `if:`. A conditional job beside the "
        "gate is one `needs:` away from skipping the gate into a green tick."
    )


def strings_within(node: Any) -> Iterator[str]:
    """Every string anywhere inside `node`, keys included.

    A rule that reads only `step["run"]` reads one of the places a step can
    name a variable. `env:`, `with:`, the step's own `name:` and a nested
    mapping are the others, and a rule that misses them is a rule about a
    spelling rather than about the step.
    """
    if isinstance(node, str):
        yield node
    elif isinstance(node, dict):
        for key, value in node.items():
            yield str(key)
            yield from strings_within(value)
    elif isinstance(node, (list, tuple)):
        for item in node:
            yield from strings_within(item)
    elif node is not None:
        yield str(node)


def without_key(node: dict, key: str) -> dict:
    """`node` without one key.

    So that a scan of a container can exclude the children it hands to a
    scan of their own, and the three scans below can be shown to cover the
    whole document between them rather than merely to look thorough.
    """
    return {name: value for name, value in node.items() if name != key}


def check_only_the_receipt_checker_writes_the_gates_job_summary(path: Path) -> None:
    """One author for the gate's job summary: the checker, writing to the
    file GitHub gave it.

    `$GITHUB_STEP_SUMMARY` is a per-STEP file, and GitHub concatenates every
    step's copy into the one summary a reviewer reads. So the scrub inside
    `scripts/check_allowlist_receipts.py` — which takes the verdict wording
    out of every line it prints that is not the verdict — protects only the
    text that script writes. A sibling step in the same job appending
    `**POLICY GATE VERDICT: green ...**` to its own summary file put a green
    verdict into the summary of a RED run, above the real one, and nothing in
    the checker could see it, let alone remove it: the checker never reads
    that file. Measured, not reasoned about — the mutation in
    `test_a_step_that_writes_the_job_summary_beside_the_checker_is_rejected`
    runs both blocks against a failing tree and reads the green sentence out
    of the resulting summary.

    WHAT THIS RULE ENFORCES, exactly, and it is the whole of the sentence
    above that this rule is entitled to:

      * `GITHUB_STEP_SUMMARY` is named NOWHERE in the parsed workflow — not
        in a step's `run:`, `env:`, `with:` or `name:`, not in a JOB-level
        `env:` or `defaults:`, and not in a WORKFLOW-level one. The three
        scans below are a step, a job without its steps, and the workflow
        without its jobs, which is every mapping in the file between them,
        and a fourth scan of the whole document catches anything the first
        three could not reach (a step that is not a mapping, a job that is
        not a mapping) so that the coverage is a fact and not a claim;
      * the job reporting the check runs the receipt checker in exactly one
        step;
      * and every other step in that job is one of
        `POLICY_GATE_PERMITTED_ACTIONS`.

    The job-level and workflow-level scans are here because the rule used to
    read only steps, and `env:\n  GITHUB_STEP_SUMMARY: /tmp/elsewhere` at
    either level is inherited by every step in the job — measured, it passed
    this rule and every other rule in this file, and it does not add a writer
    but SILENCES the one there is: the checker appends its verdict to
    `/tmp/elsewhere`, the job summary a reviewer opens is empty, and a red
    gate loses the only sentence that says what it found.

    WHAT IT DOES NOT ENFORCE, written down here and held open by
    `test_the_gaps_the_one_author_rule_still_has_are_the_ones_written_down`:

    1. **What the two permitted actions do.** `actions/checkout` and
       `actions/setup-python` are somebody else's code running in this job
       with the same write handle on the same summary file. This rule pins
       WHICH actions may run, never what they write.
    2. **A checker step whose own shell reconstructs the variable name.**
       This scan reads the literal `GITHUB_STEP_SUMMARY` out of the parsed
       YAML. A `run:` block in the checker's own step that assembles that
       name out of pieces, or reads it out of `env`, is not seen. Every
       OTHER `run:` step is refused outright for being neither the checker
       nor a permitted action, so this gap is one step wide.
    """
    if path.name != POLICY_GATE_WORKFLOW:
        return
    document = load(path)

    def refuse_summary_writer(where: str, node: Any, why: str) -> None:
        named = [text for text in strings_within(node) if STEP_SUMMARY_VARIABLE in text]
        assert not named, (
            f"{path.name}: {where} names {STEP_SUMMARY_VARIABLE} ({named}). {why} "
            "The job summary is per-step and concatenated, so a second writer puts "
            "a green verdict above the real one in a red run and a redirected one "
            "leaves the reviewer no verdict at all — and no scrub inside the "
            "checker can reach either. The checker is the only author, and it "
            "writes to the file GitHub hands it."
        )

    raw_jobs = document.get("jobs") if isinstance(document, dict) else None
    if isinstance(document, dict):
        refuse_summary_writer(
            "the workflow itself, outside `jobs:`",
            without_key(document, "jobs"),
            "A workflow-level `env:` is inherited by every step of every job, so it "
            "redirects the checker's own write without appearing in a single step.",
        )
    if isinstance(raw_jobs, dict):
        for job_id, job in raw_jobs.items():
            if not isinstance(job, dict):
                continue
            refuse_summary_writer(
                f"job {str(job_id)!r}, outside its `steps:`",
                without_key(job, "steps"),
                "A job-level `env:` is inherited by every step in it, so it "
                "redirects the checker's own write without appearing in a step.",
            )
            for step in steps_of(job):
                refuse_summary_writer(
                    f"step {step.get('name') or step.get('uses')!r} in job {job_id!r}",
                    step,
                    "A step names the variable to write it or to redirect it.",
                )
    # Everything the three scans above could not reach: a step that is not a
    # mapping, a job that is not a mapping, a `jobs:` that is not a mapping.
    # None of those is legal Actions, but "illegal YAML cannot be the vector"
    # is exactly the kind of reasoning this file exists to replace.
    refuse_summary_writer(
        "somewhere in the file the step, job and workflow scans do not reach",
        document,
        "This is the catch-all, so the three scans above cover the document "
        "between them as a fact rather than as a claim.",
    )

    reporting = [
        (job_id, job)
        for job_id, job in jobs_of(document).items()
        if job.get("name") == POLICY_GATE_CHECK
    ]
    assert len(reporting) == 1, (
        f"{path.name}: {len(reporting)} jobs carry `name: {POLICY_GATE_CHECK}`; this "
        "rule reads the steps of the one that reports the check"
    )
    job_id, job = reporting[0]
    checker_steps = []
    for step in steps_of(job):
        command = step.get("run")
        if isinstance(command, str) and RECEIPT_CHECKER in command:
            checker_steps.append(step)
            continue
        action = str(step.get("uses", "")).split("@")[0]
        assert action in POLICY_GATE_PERMITTED_ACTIONS, (
            f"{path.name}: step {step.get('name') or step.get('uses')!r} in job "
            f"{job_id!r} neither runs {RECEIPT_CHECKER} nor is one of "
            f"{list(POLICY_GATE_PERMITTED_ACTIONS)}. Every step in this job shares "
            "one job summary and one exit status; a step nobody wrote down is a "
            "second author of both."
        )
    assert len(checker_steps) == 1, (
        f"{path.name}: job {job_id!r} runs {RECEIPT_CHECKER} in "
        f"{len(checker_steps)} steps. The verdict is written once, out of one "
        "exit status; two runs of the checker append two verdicts."
    )


def check_the_suite_line_carries_only_whitelisted_arguments(path: Path) -> None:
    """The suite line's arguments, against a WHITELIST, and the junit pinned.

    `check_the_suite_is_never_narrowed` reads a blocklist, and a blocklist is
    a list of spellings. `python -m pytest --version --junit-xml=<path>` is
    not on it: `--version` exits 0, runs nothing and writes NO junit, so
    whatever already sits at that path is what the gate reads. Point the flag
    at a tracked file and the gate passes over committed evidence while the
    clean-tree check sees nothing move, because nothing did.

    So: every argument must be one of `SUITE_ARGUMENT_WHITELIST` or the junit
    flag in its `=` form; there must be exactly one junit; and that path must
    begin with the runner's temp directory, contain no `..`, and name no
    tracked file. The freshness marker in `scripts/check_test_results.py` is
    the other half — this rule stops the argument that writes no junit, and
    that one stops evidence written before the run.
    """
    tracked = tracked_paths()
    for name, line in pytest_lines(load(path)):
        arguments = pytest_arguments(line)
        junits: list[str] = []
        for argument in arguments:
            head, separator, tail = argument.partition("=")
            if head in JUNIT_FLAGS:
                assert separator and tail, (
                    f"{path.name}: step {name!r} spells the junit flag as {argument!r}. "
                    "It must be `--junit-xml=<path>`: the separated form hides the "
                    "path from an argument-by-argument read."
                )
                junits.append(same_path(tail))
                continue
            assert argument in SUITE_ARGUMENT_WHITELIST, (
                f"{path.name}: step {name!r} passes {argument!r} to pytest. The suite "
                f"line may carry only {sorted(SUITE_ARGUMENT_WHITELIST)} and one "
                "--junit-xml=<path>. This is a whitelist because the blocklist let "
                "--version, -h and --help through, and each exits 0 and writes no junit."
            )
        assert len(junits) == 1, (
            f"{path.name}: step {name!r} writes {len(junits)} junit path(s) ({junits}); "
            "exactly one is required, or the gate has nothing to read or a choice of what to read"
        )
        junit = junits[0]
        assert junit.startswith(RUNNER_TEMP_PREFIXES), (
            f"{path.name}: step {name!r} writes its junit to {junit!r}. It must be "
            f"under one of {list(RUNNER_TEMP_PREFIXES)}: the runner's temp directory "
            "is fresh every run, and a path inside the checkout can be a tracked file."
        )
        remainder = junit
        for prefix in RUNNER_TEMP_PREFIXES:
            if remainder.startswith(prefix):
                remainder = remainder[len(prefix):]
                break
        assert ".." not in Path(remainder).parts, (
            f"{path.name}: step {name!r} escapes the runner temp with {junit!r}"
        )
        assert remainder not in tracked and junit not in tracked, (
            f"{path.name}: step {name!r} writes its junit at {junit!r}, which is a "
            "tracked path. Committed evidence is not this run's evidence."
        )


def check_the_gate_line_is_pinned_as_a_whole_command(path: Path) -> None:
    """The gate's command line, token by token, not searched for by substring.

    Every other rule asked whether a line CONTAINS `check_test_results.py`
    and the junit path. `: python scripts/check_test_results.py "$RUNNER_TEMP/
    junit.xml"` contains both, satisfies all of them, and runs nothing: `:`
    is a shell builtin that ignores its arguments and returns 0. Measured
    2026-09-04 — that line passed all fourteen gate rules, and so did the
    same line behind `echo`.

    The shape is pinned instead: `python scripts/check_test_results.py
    <junit> --newer-than <marker>`, with both paths under the runner's temp.
    `check_the_gate_step_really_runs_the_gate` is the executed half.
    """
    document = load(path)
    gate_steps = steps_running(document, re.escape(GATE_SCRIPT))
    if not gate_steps:
        return
    for step in gate_steps:
        lines = [line for line in commands(step["run"]) if not line.startswith("set ")]
        assert len(lines) == 1, (
            f"{path.name}: the gate step {step.get('name')!r} runs {len(lines)} commands "
            f"({lines}); it runs the gate and nothing else"
        )
        found = tokens(same_path(lines[0]))
        assert tuple(found[:2]) == GATE_COMMAND_SHAPE, (
            f"{path.name}: the gate step {step.get('name')!r} begins with {found[:2]} "
            f"and must begin with {list(GATE_COMMAND_SHAPE)}. A line that merely "
            "CONTAINS the script — behind a `:`, an `echo`, or any other word — "
            "passes every substring rule and executes nothing."
        )
        assert len(found) == 5 and found[3] == GATE_MARKER_FLAG, (
            f"{path.name}: the gate step {step.get('name')!r} runs {found}; the pinned "
            f"command is {list(GATE_COMMAND_SHAPE)} <junit> {GATE_MARKER_FLAG} <marker>"
        )
        for argument in (found[2], found[4]):
            assert argument.startswith(RUNNER_TEMP_PREFIXES), (
                f"{path.name}: the gate step reads {argument!r}, which is not under "
                f"one of {list(RUNNER_TEMP_PREFIXES)}"
            )


def check_the_gate_step_really_runs_the_gate(path: Path) -> None:
    """Executed: the gate step must actually invoke the script.

    Every stub succeeds and the invocations are recorded, so the question is
    not what the line says but which command word the shell entered and with
    what first argument. Under `: python scripts/check_test_results.py x` the
    word `python` is an ARGUMENT to a builtin, no stub is entered, and this
    rule sees an empty invocation list — which is the finding.
    """
    document = load(path)
    gate_steps = steps_running(document, re.escape(GATE_SCRIPT))
    if not gate_steps:
        return
    for step in gate_steps:
        with tempfile.TemporaryDirectory() as directory:
            result = run_block_under_stubs(step["run"], set(), Path(directory), record_invocations=True)
            assert result.unmodelled == [], (
                f"{path.name}: the gate step {step.get('name')!r} could not be modelled: {result.unmodelled}"
            )
            ran_the_gate = [
                (word, arguments) for word, arguments in result.invocations
                if arguments and arguments[0] == f"scripts/{GATE_SCRIPT}"
            ]
            assert ran_the_gate, (
                f"{path.name}: the gate step {step.get('name')!r} was executed under stubs "
                f"and never invoked anything with scripts/{GATE_SCRIPT} as its first "
                f"argument. Top-level invocations were {list(result.invocations)}. A step "
                "that names the gate without running it is a step that has checked nothing."
            )


def check_the_suite_step_disables_the_path_shadows(path: Path) -> None:
    """`PYTHONSAFEPATH: '1'` on the step that runs pytest.

    `python -m pytest` puts the working directory at the head of sys.path, so
    a tracked `pytest.py` at the repository root IS pytest for that step —
    measured on 2026-09-04: exit 0, no junit, and the workflow untouched, so
    no rule in this file could see it. `tests/test_the_guards_exist.py` bans
    the tracked file; this is the interpreter refusing to look there at all.
    """
    document = load(path)
    for step in steps_running(document, r"\bpytest\b"):
        environment = step.get("env")
        value = environment.get(SAFE_PATH_VARIABLE) if isinstance(environment, dict) else None
        assert str(value) == "1", (
            f"{path.name}: the step {step.get('name')!r} runs pytest without "
            f"`{SAFE_PATH_VARIABLE}: '1'` in its env (found {value!r}). A tracked "
            "pytest.py at the root replaces the suite without touching this file."
        )


def check_the_required_workflow_holds_no_secret_at_all(path: Path) -> None:
    """`tests.yml` gets no credential, so the secrets context may not appear in
    it at all — not even in an `env:` mapping, which the corpus rule permits.

    `check_the_secrets_context_reaches_only_an_env_mapping` is deliberately the
    looser rule, because the operational workflows genuinely do bind a
    credential that way. This file does not: its own header says the job is
    given no credential deliberately, the suite must pass without one, and a
    step below asserts that at run time. Measured before this rule existed:
    binding `TOK` to the secrets context on the suite step's `env:` passed the
    whole module, while the header two hundred lines above claimed the linter
    "refuses the secrets context anywhere in this file". The rule now matches
    the sentence instead of the sentence matching nothing.

    Scoped to the required workflow by name, so adding a credential to a
    gameday or purchase workflow is still the corpus rule's business.
    """
    if path.name != TESTS_WORKFLOW:
        return
    text = path.read_text(encoding="utf-8")
    for number, line in enumerate(text.splitlines(), start=1):
        if line.lstrip().startswith("#"):
            continue
        assert not SECRET_REFERENCE.search(line) and not any(
            SECRETS_WORD.search(e.group(0)) for e in GITHUB_EXPRESSION.finditer(line)
        ), (
            f"{path.name}:{number} reaches the secrets context. This job is given no "
            "credential deliberately — that is what proves no test depends on a live "
            "provider and what makes a run on a fork safe. The name may appear in prose; "
            "the context may not appear at all."
        )


GATE_CHECKS: dict[str, Callable[[Path], None]] = {
    "no_step_or_job_continues_on_error": check_no_step_or_job_continues_on_error,
    "no_gate_workflow_binds_a_credential": check_no_gate_workflow_binds_a_credential,
    "permissions_are_read_only": check_permissions_are_read_only,
    "checkout_never_persists_credentials": check_checkout_never_persists_credentials,
    "every_piped_run_block_sets_pipefail": check_every_piped_run_block_sets_pipefail,
    "no_run_block_swallows_a_failure": check_no_run_block_swallows_a_failure,
    "the_suite_is_never_narrowed": check_the_suite_is_never_narrowed,
    "every_upload_fails_when_there_is_nothing_to_upload": check_every_upload_fails_when_there_is_nothing_to_upload,
    "the_suite_and_the_gate_are_both_present": check_the_suite_and_the_gate_are_both_present,
    "the_gate_reads_the_evidence_this_run_wrote": check_the_gate_reads_the_evidence_this_run_wrote,
    "no_workflow_overrides_the_shell": check_no_workflow_overrides_the_shell,
    "no_condition_disables_the_chain": check_no_condition_disables_the_chain,
    "the_byte_compile_step_fails_on_a_missing_directory": check_the_byte_compile_step_fails_on_a_missing_directory,
    "the_required_check_is_pinned": check_the_required_check_is_pinned,
    "the_policy_gate_runs_unconditionally": check_the_policy_gate_runs_unconditionally,
    "only_the_receipt_checker_writes_the_gates_job_summary": check_only_the_receipt_checker_writes_the_gates_job_summary,
    "the_suite_line_carries_only_whitelisted_arguments": check_the_suite_line_carries_only_whitelisted_arguments,
    "the_gate_line_is_pinned_as_a_whole_command": check_the_gate_line_is_pinned_as_a_whole_command,
    "the_gate_step_really_runs_the_gate": check_the_gate_step_really_runs_the_gate,
    "the_suite_step_disables_the_path_shadows": check_the_suite_step_disables_the_path_shadows,
    "the_required_workflow_holds_no_secret_at_all": check_the_required_workflow_holds_no_secret_at_all,
}


# --------------------------------------------------------------------------
# The rules applied to the real workflows.
# --------------------------------------------------------------------------


def test_the_workflow_directory_is_not_empty() -> None:
    assert WORKFLOWS_DIR.is_dir(), f"{WORKFLOWS_DIR} does not exist"
    assert WORKFLOW_FILES, f"No workflow files under {WORKFLOWS_DIR}; every rule here would pass by having nothing to check"


def test_every_gate_workflow_exists() -> None:
    """Absence is never a pass. A deleted tests.yml is not a workflow that
    passes every rule; it is no required check at all.

    Named `test_both_gate_workflows_exist` while there were two; renamed when
    `policy-gate.yml` made it three, because a test whose name says `both`
    over a set of three is a sentence that has stopped being true.
    """
    present = {p.name for p in GATE_FILES}
    assert present == set(GATE_WORKFLOWS), f"gate workflows missing: {sorted(set(GATE_WORKFLOWS) - present)}"


def test_the_executed_rules_have_a_shell_to_run_in() -> None:
    assert HARNESS_SHELL, "bash is not on PATH; the executed rules cannot report anything, which is a broken gate and not a clean one"


@every_workflow
@pytest.mark.parametrize("rule", sorted(CORPUS_CHECKS), ids=sorted(CORPUS_CHECKS))
def test_every_workflow_obeys_the_corpus_rules(path: Path, rule: str) -> None:
    CORPUS_CHECKS[rule](path)


@every_gate_workflow
@pytest.mark.parametrize("rule", sorted(GATE_CHECKS), ids=sorted(GATE_CHECKS))
def test_every_gate_workflow_obeys_the_gate_rules(path: Path, rule: str) -> None:
    GATE_CHECKS[rule](path)


def test_exactly_one_job_in_the_corpus_reports_the_required_check() -> None:
    found = required_check_jobs(WORKFLOW_FILES)
    assert [(f, j) for f, j, _ in found] == [(TESTS_WORKFLOW, "tests")], found


def test_exactly_one_job_in_the_corpus_reports_the_policy_gate_check() -> None:
    """The gate's context, held unique across every workflow in the repository.

    A check context is a job `name:`, and nothing scopes that name to a file.
    Until this test the uniqueness of `Policy Gate` was asserted inside
    `policy-gate.yml` alone, so any OTHER workflow could carry a job named
    `Policy Gate` that ran `exit 0`, publish a second — green, empty — check
    under the context `docs/what_we_can_and_cannot_claim.md`,
    `data/manual/README.md`, `CLAUDE.md`, `staging_provider_policy` and the
    rendered claims file all name, and the whole suite stayed green. This is
    the same sentence `test_exactly_one_job_in_the_corpus_reports_the_
    required_check` makes about `Tests`, made about the other check whose
    tick this repository asks anyone to believe.
    """
    where, job_id, _ = sole_reporter_of(WORKFLOW_FILES, POLICY_GATE_CHECK)
    assert (where, job_id) == (POLICY_GATE_WORKFLOW, POLICY_GATE_JOB_ID), (
        f"{POLICY_GATE_CHECK!r} is reported by {job_id!r} in {where}, not by "
        f"{POLICY_GATE_JOB_ID!r} in {POLICY_GATE_WORKFLOW}"
    )


def test_no_rule_in_this_file_is_vacuous() -> None:
    missing = missing_subjects(WORKFLOW_FILES)
    assert not missing, f"Nothing under {WORKFLOWS_DIR} contains: {missing}; the rules iterate over these and report green over nothing"


def test_every_real_gate_run_block_is_actually_executed() -> None:
    blocks = [(p.name, n, b) for p in GATE_FILES for n, b in run_blocks(load(p))]
    assert blocks, "no run block in any gate workflow"
    stubbed = {(f, n): command_words(b) for f, n, b in blocks}
    assert any(stubbed.values()), f"no gate run block yields a command word: {stubbed}"


def test_the_purchase_workflow_names_the_directory_the_module_actually_writes() -> None:
    """The most expensive defect in this repository, pinned: the purchase
    workflow cached and uploaded a hand-spelled path the module never wrote,
    and a 1,299,945-credit run persisted only its own report."""
    from cbb_betting_lab.competitions import CBB
    from cbb_betting_lab.providers import historical as H

    path = WORKFLOWS_DIR / "historical-purchase.yml"
    assert path.is_file(), "historical-purchase.yml is missing"
    text = path.read_text(encoding="utf-8")
    for window in (H.CARD_WINDOW, H.CLOSE_WINDOW):
        expected = str(H.cache_dir_for(CBB, Path("data/raw"), window).parent)
        assert expected in text, f"the purchase workflow does not mention {expected!r}, where `cache_dir_for` writes"


def test_the_purchase_workflow_builds_the_store_it_uploads() -> None:
    path = WORKFLOWS_DIR / "historical-purchase.yml"
    assert path.is_file()
    text = path.read_text(encoding="utf-8")
    assert "--rebuild" in text, "nothing in the purchase workflow rebuilds the store from the cached responses"
    # The STORE upload, by name. The first `upload-artifact` in the file is now
    # the raw-response upload, which deliberately precedes the rebuild (defect
    # S: persist the purchase before anything that can die). Anchoring on the
    # first occurrence made this test fail on the fix for a worse defect.
    store_upload = text.index("Upload the store, the record and the cache")
    assert text.index("--rebuild") < store_upload, (
        "the store is rebuilt after it is uploaded, so the artifact carries the "
        "previous run's store or none at all"
    )


def test_the_weekly_loop_measures_the_newest_bought_store_and_not_a_pinned_cache_key(
    tmp_path: Path,
) -> None:
    """`actions/cache` writes at its post-step ONLY when the primary key MISSED.

    The weekly loop's key — `cbb-data-v1-<WEEKLY_SEASONS>-<hashFiles(...)>` — is
    the same string every Monday, so the first Monday missed and saved, and
    every Monday after it hit that key exactly, restored the first Monday's
    `data/processed` with the bought price store inside it, and saved nothing.
    Every purchase made after that first Monday was invisible to the loop,
    which re-measured one frozen store for the rest of the season and read
    exactly like a lab that was running.

    The replacement is pinned here on four points, two of them executed. The
    card store is deleted BEFORE anything that can fail, so no path through
    the step leaves a store of unknown provenance behind — `run_weekly_loop.py`
    can report a population that is MISSING and cannot report one that is
    STALE. It is refetched from the newest purchase run whose store artifact
    has not expired. The raw-response artifact is excluded by name, because
    `historical-cache-<wave>-<window>` also ends in the window and is the
    gigabytes this step must not pull. And the run it came from and the row
    count reach the job summary, so a store that did not move this week is
    something the run says rather than something nobody can see.
    """
    from cbb_betting_lab.competitions import CBB
    from cbb_betting_lab.providers import historical as H

    path = WORKFLOWS_DIR / "weekly-refit-and-measure.yml"
    assert path.is_file(), "weekly-refit-and-measure.yml is missing"
    document = load(path)

    permissions = document.get("permissions")
    assert permissions == {"contents": "read", "actions": "read"}, (
        f"the weekly loop's permissions are {permissions!r}. It needs `actions: "
        "read` to reach the purchase's store artifact and must never hold "
        "`contents: write`."
    )

    steps = steps_of(next(iter(jobs_of(document).values())))
    restore = [i for i, s in enumerate(steps) if s.get("id") == "store"]
    loop = [i for i, s in enumerate(steps) if "run_weekly_loop.py" in str(s.get("run", ""))]
    assert restore, (
        "no step with `id: store` restores the bought price store. Without it "
        "the store arrives only inside the pinned `cbb-data-v1` cache, which "
        "saves once and is then frozen for the rest of the season."
    )
    assert loop, "no step in the weekly workflow runs run_weekly_loop.py"
    assert restore[0] < loop[0], (
        "the store is restored after the loop that measures it, so the loop "
        "reads whatever the cache left behind"
    )

    step = steps[restore[0]]
    environment = step.get("env", {})
    assert environment.get("WINDOW") == H.CARD_WINDOW.name, (
        f"the step names window {environment.get('WINDOW')!r}; the loop's "
        f"backtest scores {H.CARD_WINDOW.name!r}"
    )
    expected_store = str(H.store_path(CBB, Path("data/processed"), H.CARD_WINDOW))
    assert environment.get("STORE") == expected_store, (
        f"the step names {environment.get('STORE')!r}; `historical.store_path` "
        f"writes {expected_store!r}. A hand-spelled path the module never "
        "writes is the defect this repository already paid 1,299,945 credits for."
    )
    purchase = environment.get("PURCHASE_WORKFLOW", "")
    assert (WORKFLOWS_DIR / purchase).is_file(), (
        f"the step reads artifacts from {purchase!r}, which is not a workflow "
        "in this repository"
    )
    assert "Upload the store, the record and the cache" in (
        (WORKFLOWS_DIR / purchase).read_text(encoding="utf-8")
    ), f"{purchase} does not upload a store artifact for this step to read"

    block = str(step.get("run", ""))
    lines = commands(block)
    removals = [i for i, line in enumerate(lines) if '"$STORE"' in line and line.split()[0] == "rm"]
    # `command_words`, not the first token: `RUN_IDS=$(gh run list ...)` is a
    # call to `gh` and its first token is an assignment.
    gh_calls = [i for i, line in enumerate(lines) if "gh" in command_words(line)]
    assert removals, "the step never deletes the store the pinned cache restored"
    assert gh_calls, "the step never asks the purchase workflow for anything"
    assert max(removals) < min(gh_calls), (
        "the stale store is deleted after the first command that can fail, so a "
        "failed lookup leaves last season's store on disk for the loop to "
        "re-measure as though it were this week's"
    )
    assert "historical-cache-" in block, (
        "the step does not exclude `historical-cache-<wave>-<window>`, the raw "
        "response artifact, which also ends in the window name and is orders of "
        "magnitude larger than the store"
    )
    reported = [
        line for line in lines
        if "GITHUB_STEP_SUMMARY" in line and "ROWS" in line and "FROM_RUN" in line
    ]
    assert reported, (
        "no line writes both the run the store came from and its row count to "
        f"the job summary; the step writes: {lines}"
    )
    assert any("::warning::" in line for line in lines), (
        "the step restores nothing quietly when no artifact survives"
    )

    def sandbox(name: str) -> Path:
        made = tmp_path / name
        made.mkdir()
        return made

    # EXECUTED, because the ordering above is a claim about what runs and not
    # about what is spelled. With BOTH `rm` and `gh` failing, whichever the
    # block reaches first is the one that gets logged: `rm` here, and `gh` from
    # any version that asks the purchase for an artifact while last season's
    # store is still on disk.
    stopped = run_block_under_stubs(block, {"rm", "gh"}, sandbox("rm"))
    assert stopped.exit_code != 0, "a failed removal is swallowed"
    assert stopped.any_failures == ["rm"], (
        "the block did not reach the removal first, so a failed lookup leaves a "
        f"store of unknown provenance on disk: {stopped.any_failures}"
    )
    assert not stopped.unmodelled, stopped.unmodelled

    # And a failed lookup or download is not swallowed either. The step's own
    # `continue-on-error` is the deliberate soft edge — the refit and the
    # demotion check do not read this store — but the block itself must report.
    unreachable = run_block_under_stubs(block, {"gh"}, sandbox("gh"))
    assert unreachable.exit_code != 0, (
        "the block reaches its end after `gh` failed, so a run that could not "
        "read the purchase reports a clean restore"
    )
    assert not unreachable.unmodelled, unreachable.unmodelled


# --------------------------------------------------------------------------
# The gameday workflow's fault paths, executed rather than read.
#
# The gameday workflow is operational: it keeps `continue-on-error` and `||
# true` on purpose, so the gate rules do not apply to it. These tests take
# three of its run blocks — restore, card, publish — render the `${{ }}`
# context GitHub would, and execute them: under stubs, where the question is
# which exit code the block reaches its end with; and, for the restore step,
# against a real scratch remote, where the question is whether an absent
# branch and a failed fetch are told apart.
# --------------------------------------------------------------------------

GAMEDAY_WORKFLOW = "cbb-gameday-refresh.yml"
#: The capture workflow, whose restore and publish blocks are executed here for
#: the same reason the gameday ones are: both restore evidence that cannot be
#: rebuilt from a ref and then write back to it, and a restore that fails open
#: is how the whole history gets replaced by one run's.
LINE_MOVEMENT_WORKFLOW = "line-movement.yml"
#: `${{ expr }}`, which GitHub substitutes before bash ever sees the block. Bash
#: reads an unrendered one as a bad substitution, so the harness renders them
#: first, and refuses an expression it was not given a value for.
EXPRESSION = re.compile(r"\$\{\{\s*(.*?)\s*\}\}")
#: The one line every step that talks to the remote names it on — the gameday
#: restore, the capture restore and the capture publish, all spelled
#: identically. The real-git tests replace exactly this line with a scratch
#: path and nothing else, so a change to how the remote is spelled is a change
#: those tests see rather than one they run around.
RESTORE_REMOTE_LINE = 'REMOTE="https://x-access-token:${GH_TOKEN}@github.com/${{ github.repository }}"'
#: A line that REPLAYS git's captured stderr, as opposed to the `2>"$GIT_ERROR"`
#: redirections that WRITE it: an occurrence of the variable that no redirection
#: operator immediately precedes. Written this way so a replay added through
#: `cat` or `printf` instead of the redacting `sed` is still seen as a replay
#: and still has to redact.
REPLAYS_GIT_ERROR = re.compile(r'(?<![<>])"\$GIT_ERROR"')
#: What the `${{ }}` context holds on a real scheduled morning run, as far as
#: these three blocks read it. Outcomes are supplied per case.
GAMEDAY_CONTEXT: dict[str, str] = {
    "github.repository": "owner/repository",
    "github.server_url": "https://github.com",
    "github.run_id": "1",
    "inputs.rehearsal_slate_date": "",
    "inputs.rehearsal_slate_date || ''": "",
    "inputs.credit_cap || '40000'": "40000",
    "steps.identity.outputs.day": "2026-11-02",
    "steps.identity.outputs.slot": "morning",
    "steps.identity.outputs.trigger": "schedule",
    "steps.card.outputs.decision || 'degraded'": "blocked",
    "steps.second_opinion.outcome": "success",
    "steps.layer_audit.outcome": "success",
    "steps.line_moves.outcome": "success",
    "steps.spread_bias.outcome": "success",
    "steps.closing_alarm.outcome": "success",
    "steps.decision_rule.outcome": "success",
    "steps.nightly_learning.outcome": "success",
    "steps.settle.outputs.props_excluded": "",
}


def rendered(block: str, values: dict[str, str] | None = None) -> str:
    context = {**GAMEDAY_CONTEXT, **(values or {})}

    def substitute(match: re.Match[str]) -> str:
        expression = match.group(1)
        assert expression in context, f"the block reads `${{{{ {expression} }}}}` and this test gave it no value"
        return context[expression]

    text = EXPRESSION.sub(substitute, block)
    assert "${{" not in text, text
    return text


def workflow_step(workflow_name: str, job_id: str, step_id: str) -> str:
    """One `run:` block, by workflow, job and step id.

    Addressed by ID rather than by position or name, because a step that loses
    its id stops being findable and this raises instead of silently grading
    nothing — which is the failure mode these executed tests exist to avoid.
    """
    document = load(WORKFLOWS_DIR / workflow_name)
    for step in steps_of(jobs_of(document)[job_id]):
        if step.get("id") == step_id:
            assert isinstance(step.get("run"), str), f"step {step_id!r} has no run block"
            return step["run"]
    raise AssertionError(f"{workflow_name} has no step with id {step_id!r} in the {job_id} job")


def gameday_step(step_id: str) -> str:
    return workflow_step(GAMEDAY_WORKFLOW, "card", step_id)


def line_movement_step(step_id: str) -> str:
    return workflow_step(LINE_MOVEMENT_WORKFLOW, "capture", step_id)


def runner_file(sandbox: Path, name: str) -> str:
    return (sandbox / name.lower()).read_text(encoding="utf-8")


#: What a card prints on its way to a verdict, shortened to the lines the step
#: reads. The real script prints `degraded=` and then `decision=` as its last
#: two lines; a refusal prints `decision=refused` and no `degraded=` line.
CARD_CLEAN = "Froze 412 wager(s) offered.\ndegraded=false\ndecision=no-selections\n"
CARD_DEGRADED = "::warning::the board was stale\ndegraded=true\ndecision=no-selections\n"
CARD_REFUSED = "::error::Refusing to start.\ndecision=refused\n"
CARD_TRACEBACK = "Traceback (most recent call last):\n  ValueError: the identity does not reconcile\n"


def run_card_step(
    root: Path, *, prints: str, status: int | str, tee_fails: bool = False
) -> tuple[subprocess.CompletedProcess[str], Path]:
    """The card block, executed against a card of known stdout and known exit
    status, with the real `tee`, `grep` and `tail` behind it.

    The stub harness cannot ask this question: its `tee` never reads its
    stdin, so the card's own `printf` dies of SIGPIPE and every card it models
    exits 141 whatever the stub was told to return. The exit code IS the
    contract here, so the card is faked and everything else is real.

    `status` is the number the card exits with; `"killed"` is the runner's OOM
    killer taking it (SIGKILL, 137), which no `return` can model.
    """
    block = rendered(gameday_step("card"))
    workspace = root / "card-workspace"
    if workspace.exists():
        shutil.rmtree(workspace)
    workspace.mkdir()
    # `exec sh -c 'kill -KILL $$'`, not `kill $BASHPID`: the pipeline element
    # has to die of the signal itself for the status to be a real 137, and
    # `BASHPID` does not exist in the bash 3.2 some of these machines carry.
    ending = "exec sh -c 'kill -KILL $$'" if status == "killed" else f"return {status}"
    preamble = ["python() {", "  printf '%s' " + _quote(prints), "  " + ending, "}"]
    if tee_fails:
        # A tee that writes everything it was given and then reports a
        # failure: the transcript survives and tee's status describes tee.
        preamble.append('tee() { command tee "$@"; return 1; }')
    script = workspace / "run_block.sh"
    script.write_text("\n".join(preamble) + "\n" + block, encoding="utf-8")
    environment = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "HOME": str(workspace),
        "LC_ALL": "C",
        "CBB_ODDS_API_KEY": "set",
    }
    for name in RUNNER_FILE_VARIABLES:
        target = workspace / name.lower()
        target.write_text("", encoding="utf-8")
        environment[name] = str(target)
    assert HARNESS_SHELL
    completed = subprocess.run(
        [HARNESS_SHELL, "-e", str(script)], cwd=workspace, env=environment,
        capture_output=True, text=True, timeout=60,
    )
    return completed, workspace


def test_the_card_step_models_every_command_and_refuses_without_its_credential(tmp_path: Path) -> None:
    """Two questions the stub harness can still answer about the card block:
    that every command in it is modelled — a block with an unmodelled command
    was never executed by anything — and that with no credential bound it
    exits before invoking a single command."""
    block = rendered(gameday_step("card"))
    assert ENABLES_PIPEFAIL.search(commands(block)[0]), (
        "the card step does not open with `set -o pipefail`; without it the pipeline's "
        "status is tee's and the card's own exit code is unreadable"
    )
    modelled = run_block_under_stubs(block, set(), tmp_path, environment={"CBB_ODDS_API_KEY": "set"})
    assert modelled.unmodelled == [], modelled

    without_credential = run_block_under_stubs(block, set(), tmp_path)
    assert without_credential.exit_code != 0 and without_credential.any_failures == [], (
        "the card step ran the card without its credential name bound"
    )


def test_a_refused_or_degraded_card_is_not_a_failed_card_step(tmp_path: Path) -> None:
    """The rejected fix's defect: `set -euo pipefail` alone turned the card's
    DELIBERATE non-zero exits into a fault. `run_gameday_card.py` returns 2 on
    a refusal and `return 1 if run.is_degraded else 0` on its last line — both
    are runs that reached a verdict, rendered a card and are meant to be
    published stamped with the word they printed. Failing the step on either
    hands the run to the `if: failure()` step, which overwrites that card with
    a fault card, and loses the `decision=` word on the way.

    So: exit 0, 1 and 2 with a decision word behind them all leave the step
    successful, and each publishes the word the card actually printed."""
    for status, prints, decision, health in (
        (0, CARD_CLEAN, "no-selections", "false"),
        (1, CARD_DEGRADED, "no-selections", "true"),
        (2, CARD_REFUSED, "refused", "unknown"),
    ):
        completed, workspace = run_card_step(tmp_path, prints=prints, status=status)
        output = runner_file(workspace, "GITHUB_OUTPUT")
        assert completed.returncode == 0, (
            f"a card that exited {status} after printing decision={decision} failed the step: "
            f"{completed.stdout}{completed.stderr}"
        )
        assert f"decision={decision}\n" in output, f"exit {status}: {output!r}"
        assert f"card_degraded={health}\n" in output, f"exit {status}: {output!r}"


def test_a_card_that_could_not_run_fails_the_card_step(tmp_path: Path) -> None:
    """The other half of the contract, and the half the old test pinned
    backwards. A card that never reached a verdict is a fault: a traceback
    (Python's own exit 1, with no `decision=` line behind it — the status
    alone cannot tell it from a degraded run, which also exits 1), a killed
    process, an exit code the script does not define. Each one must fail the
    step, and the decision word must survive whenever the card printed one:
    what it decided before it died is evidence, not noise."""
    crashed, workspace = run_card_step(tmp_path, prints=CARD_TRACEBACK, status=1)
    assert crashed.returncode != 0, "a card that printed no decision passed as a verdict"
    assert "decision=" not in runner_file(workspace, "GITHUB_OUTPUT"), (
        "a card that printed no decision word had one invented for it"
    )

    killed, workspace = run_card_step(tmp_path, prints=CARD_CLEAN, status="killed")
    assert killed.returncode != 0, "a killed card (SIGKILL, 137) read green"
    assert "decision=no-selections\n" in runner_file(workspace, "GITHUB_OUTPUT"), (
        "the card printed a decision and being killed erased it"
    )

    undefined, workspace = run_card_step(tmp_path, prints=CARD_CLEAN, status=3)
    assert undefined.returncode != 0, "an exit code the card script does not define read green"


def test_the_card_step_never_reports_tees_status(tmp_path: Path) -> None:
    """The original defect and its overcorrection, from the same block. Both
    directions: a failing `tee` does not fail a card that reached a verdict,
    and a succeeding `tee` does not green a card that did not. `PIPESTATUS`,
    not the pipeline's own status, is what this step reads."""
    survived, workspace = run_card_step(tmp_path, prints=CARD_CLEAN, status=0, tee_fails=True)
    assert survived.returncode == 0, (
        "tee failed over a card that returned a decision and the step reported tee's status: "
        f"{survived.stdout}{survived.stderr}"
    )
    assert "decision=no-selections\n" in runner_file(workspace, "GITHUB_OUTPUT")

    still_a_fault, workspace = run_card_step(tmp_path, prints=CARD_TRACEBACK, status=1, tee_fails=True)
    assert still_a_fault.returncode != 0, "a crashed card read green because tee was blamed instead"


def run_health(
    tmp_path: Path, *, card_degraded: str, card: str = "success", claims: str = "success"
) -> BlockRun:
    """The health block, executed with the card rendered and every other step
    successful, so the only variable is the one the case is about."""
    outputs = tmp_path / "data/outputs"
    outputs.mkdir(parents=True, exist_ok=True)
    (outputs / "cbb_gameday_card.md").write_text("# CBB card\n", encoding="utf-8")
    block = rendered(
        gameday_step("health"),
        {
            "steps.feeds.outcome": "success",
            "steps.settle.outcome": "success",
            "steps.card.outcome": card,
            "steps.restore.outcome": "success",
            "steps.card.outputs.card_degraded": card_degraded,
            "steps.claims.outcome": claims,
        },
    )
    return run_block_under_stubs(block, set(), tmp_path)


def test_ungraded_props_are_a_warning_and_never_a_degraded_run(tmp_path: Path) -> None:
    """Every runner refuses to grade a prop (the census inputs are gitignored),
    so the settle pass exits 3 and the step records `props_excluded`. That
    used to be read as "Settlement did not run": every card was stamped
    degraded and the backup slot re-bought the board for the same refusal.
    It is named as a warning on every run instead, and the run stays clean."""
    outputs = tmp_path / "data/outputs"
    outputs.mkdir(parents=True, exist_ok=True)
    (outputs / "cbb_gameday_card.md").write_text("# CBB card\n", encoding="utf-8")
    block = rendered(
        gameday_step("health"),
        {
            "steps.feeds.outcome": "success",
            "steps.settle.outcome": "success",
            "steps.settle.outputs.props_excluded": "true",
            "steps.card.outcome": "success",
            "steps.restore.outcome": "success",
            "steps.card.outputs.card_degraded": "false",
            "steps.claims.outcome": "success",
        },
    )
    result = run_block_under_stubs(block, set(), tmp_path)
    assert result.exit_code == 0 and result.unmodelled == [], result
    assert "degraded=false\n" in runner_file(tmp_path, "GITHUB_OUTPUT"), (
        "ungraded props made the run degraded again"
    )
    assert "player markets went ungraded" in gameday_step("health")


def test_a_card_that_reported_itself_degraded_makes_the_run_degraded(tmp_path: Path) -> None:
    """A degraded card now leaves the card step SUCCESSFUL, which is right —
    it reached a verdict — so the health step can no longer learn about it
    from that step's outcome alone. It reads the card's own `degraded=` line
    instead. Without this the feed carried `degraded: "false"` over a card
    that said it was degraded, and the already-published guard let that card
    stand instead of letting the next slot replace it."""
    clean = run_health(tmp_path, card_degraded="false")
    assert clean.exit_code == 0 and clean.unmodelled == [], clean
    assert "degraded=false\n" in runner_file(tmp_path, "GITHUB_OUTPUT"), runner_file(tmp_path, "GITHUB_OUTPUT")

    for reported in ("true", "unknown", ""):
        degraded = run_health(tmp_path, card_degraded=reported)
        assert degraded.exit_code == 0 and degraded.unmodelled == [], degraded
        assert "degraded=true\n" in runner_file(tmp_path, "GITHUB_OUTPUT"), (
            f"the card reported its health as {reported!r} and the run was stamped clean"
        )


def test_a_claims_report_that_did_not_rebuild_makes_the_run_degraded(tmp_path: Path) -> None:
    """The step is `continue-on-error` on purpose and the health step read
    nothing about it, so a failed rebuild was invisible.

    `data/outputs/cbb_what_we_can_claim.md` is TRACKED, so a fresh checkout
    always holds the committed copy. When `run_what_we_can_claim.py` exited
    non-zero the file was still there, the publish step's
    `add latest_what_we_can_claim.md` hashed it, and card-feed received the
    committed document as this run's — stamped `degraded: "false"`, so the
    clobber guard treated the run as clean and the already-published job stood
    the backup trigger down. No reader could tell a report this run measured
    from one it inherited.

    Both directions: a rebuilt report leaves the run clean, and every way the
    step can fail to succeed makes it degraded. The list is not just
    `failure`, because "not success" is the question — a cancelled or skipped
    step did not write the document either."""
    clean = run_health(tmp_path, card_degraded="false", claims="success")
    assert clean.exit_code == 0 and clean.unmodelled == [], clean
    assert "degraded=false\n" in runner_file(tmp_path, "GITHUB_OUTPUT"), runner_file(tmp_path, "GITHUB_OUTPUT")

    for reported in ("failure", "skipped", "cancelled", ""):
        stale = run_health(tmp_path, card_degraded="false", claims=reported)
        assert stale.exit_code == 0 and stale.unmodelled == [], stale
        assert "degraded=true\n" in runner_file(tmp_path, "GITHUB_OUTPUT"), (
            f"the claims rebuild reported {reported!r} and the run was stamped clean, "
            "so the checkout's committed claims document went to the feed as this run's"
        )


def test_every_soft_step_before_the_health_step_is_read_by_it() -> None:
    """A `continue-on-error` step that nothing consults is a failure the run
    never records, and the health step is the one place that decides.

    `Rebuild the claims report` was such a step. It carried no `id` at all, so
    its outcome was not even addressable, and the chain above is what that
    cost. The rule is read off the file rather than written down here, so a
    soft step added tomorrow is covered without anyone editing a list.

    SCOPED TO THE STEPS THE HEALTH STEP CAN ACTUALLY READ, and the scope is
    the honest half of this rule. A step's `outcome` is empty while the steps
    before it are still running, so `Assemble the card comment` and `Write the
    card to the run summary`, which sit BELOW the health step, cannot be
    consulted from it whatever id they carry — closing those would take a
    reordering, not an id, and a rule demanding an id for them would be
    demanding something that does not work. What stands for them instead is
    that neither can take a document off the feed: the assembler's `else`
    branch always writes `card_comment.md`, and the summary writer touches no
    file the publish step reads."""
    steps = steps_of(jobs_of(load(WORKFLOWS_DIR / GAMEDAY_WORKFLOW))["card"])
    health = next(index for index, step in enumerate(steps) if step.get("id") == "health")
    block = steps[health]["run"]
    soft = [step for step in steps[:health] if step.get("continue-on-error") is True]
    assert soft, "no soft step runs before the health step any more, so this rule grades nothing"
    unread = [
        step.get("name")
        for step in soft
        if not step.get("id") or f"steps.{step['id']}.outcome" not in block
    ]
    assert not unread, (
        f"{GAMEDAY_WORKFLOW}: {unread} may fail without failing the step and the health "
        "step never reads them, so the run is stamped clean — and whatever they should "
        "have written is published as this run's out of whatever the checkout carried"
    )


def test_a_failed_feed_fetch_fails_the_restore_step(tmp_path: Path) -> None:
    """The defect: `if ! git fetch ...; then echo 'No card-feed branch'; exit 0`
    read every failure as an absent branch. Executed with git failing, the
    block must exit non-zero, record `feed=unreachable`, and write the
    refusal into the step summary — and never claim the branch is absent."""
    block = rendered(gameday_step("restore"))

    failed = run_block_under_stubs(block, {"git"}, tmp_path)
    assert "git" in failed.any_failures, "git was never invoked, so nothing was tested"
    assert failed.unmodelled == [], failed
    assert failed.exit_code != 0, "the feed fetch failed and the restore step still exited 0"
    output = runner_file(tmp_path, "GITHUB_OUTPUT")
    assert "feed=unreachable" in output and "feed=absent" not in output and "feed=restored" not in output, output
    assert "Not published" in runner_file(tmp_path, "GITHUB_STEP_SUMMARY")

    everything = run_block_under_stubs(block, None, tmp_path)
    assert everything.exit_code != 0


def scratch_remote(root: Path) -> str:
    """A real, empty bare repository, addressed by the `file://` transport the
    shallow fetch needs (a plain path ignores `--depth`)."""
    remote = root / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", str(remote)], check=True)
    return remote.as_uri()


def push_card_feed(root: Path, ledger: str | None, snapshots: dict[str, str], *, gzipped: bool = False) -> None:
    """A real orphan commit on refs/heads/card-feed in the scratch remote,
    built with the same plumbing the publish step uses.

    `ledger=None` builds a tip with NO `forward_evidence.csv` entry at all,
    which is the legitimate first run; `ledger=""` builds one whose blob is
    there and empty, which is what a run killed mid-`to_csv` leaves. The two
    used to print the same sentence and exit the same way, and telling them
    apart is the whole point of the test that asks for the second.
    """
    remote = root / "remote.git"

    def blob(text: str) -> str:
        return subprocess.run(
            ["git", "-C", str(remote), "hash-object", "-w", "--stdin"],
            input=text, capture_output=True, text=True, check=True,
        ).stdout.strip()

    def tree(entries: str) -> str:
        return subprocess.run(
            ["git", "-C", str(remote), "mktree"], input=entries, capture_output=True, text=True, check=True
        ).stdout.strip()

    snapshot_tree = tree("".join(f"100644 blob {blob(body)}\t{name}\n" for name, body in snapshots.items()))
    def gz_blob(text: str) -> str:
        return subprocess.run(
            ["git", "-C", str(remote), "hash-object", "-w", "--stdin"],
            input=gzip.compress(text.encode("utf-8"), mtime=0), capture_output=True, check=True,
        ).stdout.decode().strip()

    if ledger is None:
        entries = ""
    elif gzipped:
        entries = f"100644 blob {gz_blob(ledger)}\tforward_evidence.csv.gz\n"
    else:
        entries = f"100644 blob {blob(ledger)}\tforward_evidence.csv\n"
    root_tree = tree(f"{entries}040000 tree {snapshot_tree}\tsnapshots\n")
    # `commit-tree` refuses without a committer identity, and a CI runner has no
    # global git config — the identity travels in the environment so the test does
    # not depend on whose machine it runs on, and does not write anyone's config.
    commit = subprocess.run(
        ["git", "-C", str(remote), "commit-tree", root_tree, "-m", "tip"],
        capture_output=True,
        text=True,
        check=True,
        env={**os.environ, **GIT_IDENTITY},
    ).stdout.strip()
    subprocess.run(["git", "-C", str(remote), "update-ref", "refs/heads/card-feed", commit], check=True)


#: A committer for the throwaway remotes these tests build. Never a real
#: identity, never written to a config file: a test that needs `git config
#: --global` to have been run is a test that passes on a laptop and fails on a
#: runner, which is exactly what happened.
GIT_IDENTITY = {
    "GIT_AUTHOR_NAME": "cbb tests",
    "GIT_AUTHOR_EMAIL": "tests@example.invalid",
    "GIT_COMMITTER_NAME": "cbb tests",
    "GIT_COMMITTER_EMAIL": "tests@example.invalid",
}


def run_restore_for_real(root: Path, remote_url: str) -> tuple[subprocess.CompletedProcess[str], Path]:
    """The restore block, with its remote line and nothing else replaced,
    executed with real git inside a fresh checkout-shaped directory."""
    block = gameday_step("restore")
    assert block.count(RESTORE_REMOTE_LINE) == 1, "the restore step no longer names its remote on the one line this test replaces"
    block = rendered(block.replace(RESTORE_REMOTE_LINE, f'REMOTE="{remote_url}"'))
    workspace = root / "workspace"
    if workspace.exists():
        shutil.rmtree(workspace)
    workspace.mkdir()
    subprocess.run(["git", "init", "-q", str(workspace)], check=True)
    script = workspace / "run_block.sh"
    script.write_text(block, encoding="utf-8")
    environment = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(workspace), "LC_ALL": "C", "GH_TOKEN": "unused"}
    for name in RUNNER_FILE_VARIABLES:
        target = workspace / name.lower()
        target.write_text("", encoding="utf-8")
        environment[name] = str(target)
    assert HARNESS_SHELL
    completed = subprocess.run(
        [HARNESS_SHELL, "-e", str(script)], cwd=workspace, env=environment, capture_output=True, text=True, timeout=120
    )
    return completed, workspace


def test_the_restore_step_tells_an_absent_branch_from_a_failed_fetch(tmp_path: Path) -> None:
    """Against a real remote in all three states. Absent: the legitimate
    first run, exit 0 and `feed=absent`. Present: the ledger and every
    snapshot come back byte for byte and `feed=restored`. Unreachable: exit
    non-zero, `feed=unreachable`, the refusal in the summary, and nothing on
    disk that could be mistaken for a restored feed."""
    remote = scratch_remote(tmp_path)

    absent, workspace = run_restore_for_real(tmp_path, remote)
    assert absent.returncode == 0, absent.stderr
    assert "feed=absent" in runner_file(workspace, "GITHUB_OUTPUT")
    assert not (workspace / "data/processed/cbb_forward_evidence.csv").exists()
    assert runner_file(workspace, "GITHUB_STEP_SUMMARY") == ""

    ledger = "snapshot_date,game_id,edge\n2026-11-01,401,0.01\n2026-11-01,402,-0.02\n"
    snapshots = {"2026-11-01.csv": "game_id,price\n401,-110\n", "2026-11-02.csv": "game_id,price\n402,+105\n"}
    push_card_feed(tmp_path, ledger, snapshots)
    present, workspace = run_restore_for_real(tmp_path, remote)
    assert present.returncode == 0, present.stderr
    assert "feed=restored" in runner_file(workspace, "GITHUB_OUTPUT")
    assert (workspace / "data/processed/cbb_forward_evidence.csv").read_text(encoding="utf-8") == ledger
    for name, body in snapshots.items():
        assert (workspace / "data/archive/priced_snapshots" / name).read_text(encoding="utf-8") == body
    assert "Ledger restored: 2 rows." in present.stdout

    unreachable, workspace = run_restore_for_real(tmp_path, (tmp_path / "no-such-remote.git").as_uri())
    assert unreachable.returncode != 0, "an unreachable remote was read as an absent branch"
    output = runner_file(workspace, "GITHUB_OUTPUT")
    assert "feed=unreachable" in output and "feed=absent" not in output, output
    assert "Not published" in runner_file(workspace, "GITHUB_STEP_SUMMARY")
    assert not (workspace / "data/processed/cbb_forward_evidence.csv").exists()
    assert "No card-feed branch" not in unreachable.stdout + unreachable.stderr


def test_the_restore_step_reads_the_gzipped_ledger(tmp_path: Path) -> None:
    """The ledger rides gzipped on card-feed since 2026-12-02: the plain CSV
    reached 102 MB, GitHub refuses any blob over 100 MB, and every publish was
    rejected whole, so no card reached the feed. A tip holding
    `forward_evidence.csv.gz` restores byte for byte."""
    remote = scratch_remote(tmp_path)
    ledger = "snapshot_date,game_id,edge\n2026-11-01,401,0.01\n2026-11-01,402,-0.02\n"
    push_card_feed(tmp_path, ledger, {"2026-11-01.csv": "game_id,price\n401,-110\n"}, gzipped=True)
    present, workspace = run_restore_for_real(tmp_path, remote)
    assert present.returncode == 0, present.stderr
    output = runner_file(workspace, "GITHUB_OUTPUT")
    assert "feed=restored" in output and "ledger=" not in output, output
    assert (workspace / "data/processed/cbb_forward_evidence.csv").read_text(encoding="utf-8") == ledger
    assert "Ledger restored: 2 rows." in present.stdout


def test_a_tip_that_holds_no_ledger_is_not_one_that_could_not_be_read(tmp_path: Path) -> None:
    """The same conflation the step refuses one level up, refused per file.

    `if git show refs/card-feed-tip:forward_evidence.csv > "$TMP" && [ -s
    "$TMP" ]` printed `No ledger on card-feed yet.` for BOTH a tree that holds
    no ledger — the legitimate first run — and a ledger whose blob could not be
    read, and exited 0 either way with `feed=restored` already written. The
    second is the expensive one: with no local ledger and no `.settled` markers
    (they are runner-local and were never published), `settle_snapshots`
    re-grades the whole archive, `append_ledger` reads `before = 0` so its
    shrink refusal cannot fire, and the publish step's carry-forward `elif`
    does not fire either because it tests for ABSENCE and the file is there.
    The season comes back rebuilt with this run's `settled_at` on every row.

    Both states are built for real on a scratch remote: a tip with no
    `forward_evidence.csv` entry at all, and a tip whose entry is the empty
    blob — which is what a run killed mid-`to_csv` leaves, `stores.py`'s write
    not being atomic.
    """
    remote = scratch_remote(tmp_path)
    snapshots = {"2026-11-01.csv": "game_id,price\n401,-110\n"}

    push_card_feed(tmp_path, None, snapshots)
    first_run, workspace = run_restore_for_real(tmp_path, remote)
    assert first_run.returncode == 0, first_run.stderr
    output = runner_file(workspace, "GITHUB_OUTPUT")
    assert "feed=restored" in output and "ledger=none" in output, output
    assert "ledger=unreadable" not in output, output
    assert not (workspace / "data/processed/cbb_forward_evidence.csv").exists()
    assert (workspace / "data/archive/priced_snapshots/2026-11-01.csv").exists(), (
        "a tip with no ledger is still a tip whose snapshots restore"
    )
    assert runner_file(workspace, "GITHUB_STEP_SUMMARY") == "", (
        "a first run on this branch refused, and it is not a fault"
    )

    push_card_feed(tmp_path, "", snapshots)
    unreadable, workspace = run_restore_for_real(tmp_path, remote)
    assert unreadable.returncode != 0, (
        "the tip holds a ledger this run could not read and the restore step exited 0; "
        "the settle pass would have rebuilt the season and the publish step would have pushed it"
    )
    output = runner_file(workspace, "GITHUB_OUTPUT")
    assert "ledger=unreadable" in output and "ledger=none" not in output, output
    assert "Not published" in runner_file(workspace, "GITHUB_STEP_SUMMARY")
    assert not (workspace / "data/processed/cbb_forward_evidence.csv").exists()
    assert "No ledger on card-feed yet" not in unreadable.stdout + unreadable.stderr, (
        "an unreadable ledger printed what an empty season prints"
    )


def test_an_unreachable_remote_leaves_gits_own_message_in_the_log(tmp_path: Path) -> None:
    """`2>&1` into /dev/null made the `feed=unreachable` path undiagnosable:
    the run said it could not ask the remote and never said why, so a DNS
    failure, an expired token and a 500 read identically — on the one run
    that ever takes this path. git's own message must reach the log."""
    remote = (tmp_path / "no-such-remote.git").as_uri()
    unreachable, _ = run_restore_for_real(tmp_path, remote)
    assert unreachable.returncode != 0
    logged = unreachable.stdout + unreachable.stderr
    assert "no-such-remote.git" in logged, (
        f"the restore step refused without saying what git said: {logged!r}"
    )
    assert "does not appear to be a git repository" in logged or "Could not read from remote" in logged, logged


#: The restore blocks, by workflow. Both capture git's stderr and replay it on
#: the paths that refuse, so both are held to the same two rules below.
RESTORE_BLOCK_OF = {
    GAMEDAY_WORKFLOW: lambda: gameday_step("restore"),
    LINE_MOVEMENT_WORKFLOW: lambda: line_movement_step("restore"),
}


@pytest.mark.parametrize("workflow_name", sorted(RESTORE_BLOCK_OF), ids=sorted(RESTORE_BLOCK_OF))
def test_a_restore_step_blanks_a_credential_out_of_the_message_it_replays(
    tmp_path: Path, workflow_name: str
) -> None:
    """The message git writes is replayed, and the remote it names carries the
    token. git strips the userinfo out of the URL it prints; this proves the
    step does not depend on it doing so. Executed: the block's own redaction
    lines, over a message that does carry one.

    The count is DERIVED rather than typed. It used to read `== 2`, which was
    the number of refusing paths on the day it was written — so closing a third
    hole in the same step turned this red for the wrong reason, and a fourth
    added without a replay would have turned it red for no reason at all. The
    two invariants are what the number was standing in for: every line that
    replays git's message redacts it, and every refusal in the step has a
    replay to explain itself with. One run in this step's life ever takes these
    paths, and it is the run that needs the reason.
    """
    lines = commands(RESTORE_BLOCK_OF[workflow_name]())
    redactions = [line for line in lines if REPLAYS_GIT_ERROR.search(line)]
    refusals = [line for line in lines if "::error::" in line]
    assert redactions, f"{workflow_name}: the restore step no longer replays git's message anywhere"
    for line in redactions:
        assert line.startswith("sed -e "), (
            f"{workflow_name}: the restore step replays git's message without redacting it: {line!r}"
        )
    assert len(redactions) == len(refusals), (
        f"{workflow_name}: the restore step refuses on {len(refusals)} path(s) and replays git's "
        f"message on {len(redactions)}. Every refusal here is a git failure, so a refusal with no "
        f"replay is a run told it could not read the feed and never told why.\n"
        f"refusals: {refusals}\nreplays: {redactions}"
    )
    carrier = tmp_path / "git_error.txt"
    carrier.write_text(
        "fatal: unable to access 'https://x-access-token:notatoken@github.com/o/r/': 500\n", encoding="utf-8"
    )
    assert HARNESS_SHELL
    for line in redactions:
        replayed = subprocess.run(
            [HARNESS_SHELL, "-c", f'GIT_ERROR="$1"\n{line}\n', "sh", str(carrier)],
            capture_output=True, text=True, timeout=30,
        )
        assert replayed.returncode == 0, replayed.stderr
        printed = replayed.stdout + replayed.stderr
        assert "notatoken" not in printed, f"the replayed message carries the credential: {printed!r}"
        assert "x-access-token:***@github.com" in printed, printed
        assert "500" in printed, f"the redaction ate the diagnosis: {printed!r}"


def test_no_workflow_pipes_a_script_through_tee_without_pipefail() -> None:
    """A pipeline's status is its LAST command's, and `tee` succeeds whatever
    the script in front of it did. That was the card defect; the same shape
    stood in front of the purchase, where the swallowed exit code is a quota
    reading nobody read before spending against it."""
    piping: list[str] = []
    offenders: list[str] = []
    for path in WORKFLOW_FILES:
        for name, block in run_blocks(load(path)):
            lines = [without_quoted_spans(line) for line in commands(block)]
            if not any(SCRIPT_THROUGH_TEE.search(line) for line in lines):
                continue
            piping.append(f"{path.name}: {name!r}")
            if not ENABLES_PIPEFAIL.search(lines[0]):
                offenders.append(f"{path.name}: {name!r} does not open with `set -o pipefail`")
            for line in lines:
                if DISABLES_PIPEFAIL.search(line):
                    offenders.append(f"{path.name}: {name!r} turns pipefail back off: {line!r}")
    assert len(piping) >= 6, (
        f"only {len(piping)} run block(s) pipe a script through tee ({piping}); this rule "
        "was written over six of them — the card, both quota readings on either side of the "
        "purchase, the quota check, and both on either side of the probe — and a rule that "
        "matches nothing reports green over everything"
    )
    assert not offenders, offenders


PUBLISH_OUTCOMES = {
    "restore failed": ("failure", "skipped", "true"),
    "run died before restore": ("skipped", "skipped", "true"),
    "restore cancelled": ("cancelled", "skipped", "unknown"),
    "restore failed, health unreadable": ("failure", "skipped", "unknown"),
}


def run_publish(
    tmp_path: Path,
    restore: str,
    card: str,
    degraded: str,
    failing: set[str],
    comment: str = "success",
) -> BlockRun:
    # `comment` is an INPUT to the harness rather than an expectation: the
    # publish block reads the comment step's outcome because the comment is
    # assembled after health runs, so health cannot see it. `rendered` raises
    # on an expression it was given no value for, which is what makes this
    # parameter necessary rather than decorative.
    block = rendered(
        gameday_step("publish"),
        {
            "steps.restore.outcome": restore,
            "steps.card.outcome": card,
            "steps.comment.outcome": comment,
            "steps.health.outputs.degraded || 'unknown'": degraded,
        },
    )
    return run_block_under_stubs(block, failing, tmp_path)


def test_a_clean_run_with_a_restored_feed_publishes(tmp_path: Path) -> None:
    """The control: the publish block runs to its end under stubs, and git is
    reached — so a refusal below is the refusal and not an accident."""
    clean = run_publish(tmp_path, "success", "success", "false", set())
    assert clean.exit_code == 0 and clean.unmodelled == [], clean
    reached = run_publish(tmp_path, "success", "success", "false", {"git"})
    assert "git" in reached.any_failures, "git was never reached on a clean run, so the refusal tests below prove nothing"


def test_the_deliberate_fault_path_still_publishes(tmp_path: Path) -> None:
    """Restore succeeded, the card failed, health says degraded: the fault
    card is published, stamped degraded. This is the path the `if: failure()`
    step exists for and it must stay open."""
    fault = run_publish(tmp_path, "success", "failure", "true", set())
    assert fault.exit_code == 0, fault
    assert "Not published" not in runner_file(tmp_path, "GITHUB_STEP_SUMMARY")


@pytest.mark.parametrize("case", sorted(PUBLISH_OUTCOMES), ids=sorted(PUBLISH_OUTCOMES))
def test_a_run_that_did_not_restore_the_feed_never_reaches_publish(tmp_path: Path, case: str) -> None:
    """The defect's second half: a fetch failure upstream must not reach the
    push. With git failing, `any_failures` is empty only if no git command
    was invoked at all — the refusal came first."""
    restore, card, degraded = PUBLISH_OUTCOMES[case]
    refused = run_publish(tmp_path, restore, card, degraded, {"git"})
    assert refused.unmodelled == [], refused
    assert refused.exit_code != 0, f"{case}: the publish step ran to its end without a restored feed"
    assert refused.any_failures == [], f"{case}: git was invoked before the refusal: {refused.any_failures}"
    assert "Not published" in runner_file(tmp_path, "GITHUB_STEP_SUMMARY"), f"{case}: the summary does not say why"


def test_a_failed_card_never_publishes_as_clean(tmp_path: Path) -> None:
    """Health derives `degraded` from the card outcome; the publish step reads
    the same fact again. If the two ever disagree, nothing is pushed."""
    disagreement = run_publish(tmp_path, "success", "failure", "false", {"git"})
    assert disagreement.exit_code != 0 and disagreement.any_failures == [], disagreement


#: What the card-feed tip holds before the run under test: three frozen days
#: and a ledger. Bodies rather than names alone, because the question these
#: tests ask is whether the BLOB survived, not whether the path did.
TIP_SNAPSHOTS = {
    "2026-11-01.csv": "game_id,book,american_odds\n401,fanduel,-110\n",
    "2026-11-02.csv": "game_id,book,american_odds\n402,fanduel,105\n",
    "2026-11-03.csv": "game_id,book,american_odds\n403,fanduel,-125\n",
}
TIP_LEDGER = "snapshot_date,game_id,edge\n2026-11-01,401,0.014\n"
#: What the card freezes on the night under test, into the same directory the
#: restore step fills. Its presence is why the all-or-nothing carry-forward
#: could never fire on a night that reached the card.
TONIGHTS_SNAPSHOT = "game_id,book,american_odds\n404,fanduel,-108\n"
#: A clean run that restored its feed — the publish step's own happy path,
#: supplied to every real-push case below so the variable is the tree alone.
CLEAN_PUBLISH = {
    "steps.restore.outcome": "success",
    "steps.card.outcome": "success",
    "steps.comment.outcome": "success",
    "steps.health.outputs.degraded || 'unknown'": "false",
}


def run_gameday_publish_for_real(
    root: Path,
    remote_url: str,
    *,
    values: dict[str, str],
    ledger: str | None = None,
    snapshots: dict[str, str] | None = None,
    root_files: dict[str, str] | None = None,
) -> tuple[subprocess.CompletedProcess[str], Path]:
    """The gameday publish block, with its remote line and nothing else
    replaced, executed with real git against a real ref and a real push.

    Every other executed test of this block stubs git and asserts an exit
    code, and an exit code cannot say what is IN the tree that was pushed —
    which is how a publish that silently dropped a day out of `snapshots/`
    stayed green. This harness exists so the tree can be enumerated off the
    remote afterwards.

    `snapshots` is what the run holds LOCALLY in
    `data/archive/priced_snapshots/` when the publish step starts: the restore
    step's output plus whatever the card froze. That directory is where a day
    goes missing, so it is the one the cases vary.
    """
    block = gameday_step("publish")
    assert block.count(RESTORE_REMOTE_LINE) == 1, (
        "the publish block no longer names its remote on the one line these tests replace"
    )
    block = rendered(block.replace(RESTORE_REMOTE_LINE, f'REMOTE="{remote_url}"'), values)
    workspace = root / "publish-workspace"
    if workspace.exists():
        shutil.rmtree(workspace)
    workspace.mkdir()
    subprocess.run(["git", "init", "-q", str(workspace)], check=True)
    # The clobber guard is invoked by the relative path the workflow spells,
    # so the REAL script travels into the workspace rather than a restatement
    # of its logic: a copy that drifted would let these tests pass over a
    # guard that no longer stands anything down.
    library = workspace / ".github/workflows/lib"
    library.mkdir(parents=True)
    shutil.copy(PROJECT_ROOT / ".github/workflows/lib/clobber_guard.sh", library / "clobber_guard.sh")
    if ledger is not None:
        (workspace / "data/processed").mkdir(parents=True, exist_ok=True)
        (workspace / "data/processed/cbb_forward_evidence.csv").write_text(ledger, encoding="utf-8")
    archive = workspace / "data/archive/priced_snapshots"
    archive.mkdir(parents=True, exist_ok=True)
    for name, body in (snapshots or {}).items():
        (archive / name).write_text(body, encoding="utf-8")
    for name, body in (root_files or {}).items():
        target = workspace / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(body, encoding="utf-8")
    script = workspace / "run_block.sh"
    script.write_text(block, encoding="utf-8")
    environment = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(workspace),
        "LC_ALL": "C", "GH_TOKEN": "unused", **GIT_IDENTITY,
    }
    for name in RUNNER_FILE_VARIABLES:
        target = workspace / name.lower()
        target.write_text("", encoding="utf-8")
        environment[name] = str(target)
    assert HARNESS_SHELL
    completed = subprocess.run(
        [HARNESS_SHELL, "-e", str(script)], cwd=workspace, env=environment,
        capture_output=True, text=True, timeout=120,
    )
    return completed, workspace


def published_tree(root: Path, path: str = "") -> list[str]:
    """The names one level of the pushed card-feed tree holds."""
    listed = subprocess.run(
        ["git", "-C", str(root / "remote.git"), "ls-tree", "--name-only", f"refs/heads/card-feed:{path}"],
        capture_output=True, text=True, check=True,
    )
    return listed.stdout.split()


def published_snapshots(root: Path) -> dict[str, str]:
    """Every snapshot BODY on the pushed card-feed tip, by name.

    Bodies and not names: a guard that kept the path and lost the contents
    would be worse than one that dropped the path, because the day would still
    look present to everything that globs the directory.
    """
    remote = root / "remote.git"
    bodies = {}
    for name in published_tree(root, "snapshots"):
        shown = subprocess.run(
            ["git", "-C", str(remote), "show", f"refs/heads/card-feed:snapshots/{name}"],
            capture_output=True, text=True, check=True,
        )
        bodies[name] = shown.stdout
    return bodies


def test_the_publish_carries_forward_a_snapshot_this_run_did_not_restore(tmp_path: Path) -> None:
    """The defect, against a real ref and a real push.

    The restore step reads the tip's snapshots blob by blob and, when one
    cannot be read, warns and carries on — exit 0, `steps.restore.outcome`
    `success`, health stamps `degraded: "false"`, and the clobber guard has no
    opinion about trees. The publish step then rebuilt `snapshots/` from the
    local directory ALONE and pushed a tree with that day simply absent, as an
    ordinary fast-forward. `data/archive/` is untracked on main, so the branch
    is the durable copy and the prices those rows were frozen at no longer
    exist.

    The all-or-nothing carry-forward beside it could not catch this: it fired
    only when the local set was COMPLETELY empty, and the card has just frozen
    tonight's day into that same directory — which is exactly what this case
    holds, so the old guard stays silent throughout.

    BOTH DIRECTIONS, because a floor that froze the tree would be no use: the
    unrestored day comes back byte for byte AND tonight's new day reaches the
    branch.
    """
    remote = scratch_remote(tmp_path)
    push_card_feed(tmp_path, TIP_LEDGER, TIP_SNAPSHOTS)
    before = tip_of(tmp_path, "refs/heads/card-feed")

    held = {name: body for name, body in TIP_SNAPSHOTS.items() if name != "2026-11-02.csv"}
    held["2026-11-04.csv"] = TONIGHTS_SNAPSHOT

    published, workspace = run_gameday_publish_for_real(
        tmp_path, remote, values=CLEAN_PUBLISH, ledger=TIP_LEDGER, snapshots=held,
        root_files={"card_comment.md": "# CBB card\n"},
    )
    assert published.returncode == 0, published.stderr
    assert tip_of(tmp_path, "refs/heads/card-feed") != before, "a clean run published nothing"

    assert published_snapshots(tmp_path) == {**TIP_SNAPSHOTS, "2026-11-04.csv": TONIGHTS_SNAPSHOT}, (
        "the day this run could not restore is not on the branch the run pushed; "
        "the branch is the only copy and the prices it was frozen at are gone"
    )
    # WHAT THE `git add` RULE CANNOT SAY. That rule is textual — it proves the
    # words are absent. This is the tree that actually reached the ref, and the
    # workspace it was built in holds a run script, the runner files and a
    # checked-out guard script, none of which may ever appear on the delivery
    # branch.
    assert published_tree(tmp_path) == [
        "forward_evidence.csv.gz", "latest_card_comment.md", "latest_status.json", "snapshots",
    ], published_tree(tmp_path)
    assert (workspace / "run_block.sh").exists(), "the harness did not build the block it claims to have run"


def published_ledger(root: Path) -> str:
    """The forward ledger on the remote's card-feed tip, decompressed."""
    raw = subprocess.run(
        ["git", "-C", str(root / "remote.git"), "show", "refs/heads/card-feed:forward_evidence.csv.gz"],
        capture_output=True, check=True,
    ).stdout
    return gzip.decompress(raw).decode("utf-8")


def test_the_publish_writes_the_ledger_gzipped_and_under_the_size_limit(tmp_path: Path) -> None:
    """The plain ledger passed GitHub's 100 MB per-file limit on 2026-12-02 and
    every card push was refused. The publish now writes `forward_evidence.csv.gz`
    and no plain copy, and the gzip decompresses to the run's ledger exactly."""
    remote = scratch_remote(tmp_path)
    push_card_feed(tmp_path, TIP_LEDGER, TIP_SNAPSHOTS)
    tonight = TIP_LEDGER + "2026-11-04,403,0.021\n"
    published, _ = run_gameday_publish_for_real(
        tmp_path, remote, values=CLEAN_PUBLISH, ledger=tonight, snapshots=dict(TIP_SNAPSHOTS),
        root_files={"card_comment.md": "# CBB card\n"},
    )
    assert published.returncode == 0, published.stderr
    tree = published_tree(tmp_path)
    assert "forward_evidence.csv.gz" in tree and "forward_evidence.csv" not in tree, tree
    assert published_ledger(tmp_path) == tonight


def test_a_run_with_no_local_ledger_carries_a_plain_tip_forward_gzipped(tmp_path: Path) -> None:
    """The first publish after the switch may hold no local ledger while the
    tip still holds the plain CSV. That copy is carried, gzipped, rather than
    dropped from the only durable record."""
    remote = scratch_remote(tmp_path)
    push_card_feed(tmp_path, TIP_LEDGER, TIP_SNAPSHOTS)
    published, _ = run_gameday_publish_for_real(
        tmp_path, remote, values=CLEAN_PUBLISH, ledger=None, snapshots=dict(TIP_SNAPSHOTS),
        root_files={"card_comment.md": "# CBB card\n"},
    )
    assert published.returncode == 0, published.stderr
    assert "forward_evidence.csv" not in published_tree(tmp_path)
    assert published_ledger(tmp_path) == TIP_LEDGER


def test_the_publish_never_hashes_a_zero_byte_snapshot_over_the_tips_copy(tmp_path: Path) -> None:
    """The same hole reached by the likelier door, and the one the restore
    step's `[ -s ]` arm is really about.

    `write_snapshot` ends in a plain non-atomic `to_csv`, so a run killed or
    OOM-ed mid-rewrite leaves a ZERO-BYTE file for that day. `add` tested
    `-f`, so the publish step hashed that empty file straight over the tip's
    good blob — a clean fast-forward, and the day's opinions gone. The next
    run's restore would then warn that it could not restore a day this one had
    destroyed, and drop it.

    A snapshot always carries a header row, so a zero-byte one is never a day
    without opinions. The tip's copy is what belongs on the branch.
    """
    remote = scratch_remote(tmp_path)
    push_card_feed(tmp_path, TIP_LEDGER, TIP_SNAPSHOTS)

    held = dict(TIP_SNAPSHOTS)
    held["2026-11-02.csv"] = ""

    published, _ = run_gameday_publish_for_real(
        tmp_path, remote, values=CLEAN_PUBLISH, ledger=TIP_LEDGER, snapshots=held,
        root_files={"card_comment.md": "# CBB card\n"},
    )
    assert published.returncode == 0, published.stderr
    assert published_snapshots(tmp_path) == TIP_SNAPSHOTS, (
        "a zero-byte local snapshot was published over the tip's copy of that day"
    )


# --------------------------------------------------------------------------
# What the gameday run carries off the runner, and what it deliberately does
# not put on the feed.
# --------------------------------------------------------------------------


def upload_paths(workflow_name: str, job_id: str) -> list[str]:
    """Every path listed by every `actions/upload-artifact` step in one job."""
    document = load(WORKFLOWS_DIR / workflow_name)
    listed: list[str] = []
    for step in steps_of(jobs_of(document)[job_id]):
        if not str(step.get("uses", "")).startswith("actions/upload-artifact"):
            continue
        declared = (step.get("with") or {}).get("path", "")
        listed.extend(piece.strip() for piece in str(declared).splitlines() if piece.strip())
    return listed


def test_the_full_board_the_card_stages_is_carried_off_the_runner() -> None:
    """The staged board was written every live night and kept by nobody.

    `run_gameday_card.py` writes every book\'s quote for every market it
    fetched to `data/staging/`, and the freeze keeps ONE row per wager at the
    best price — so every other book\'s quote for the night lived only there.
    It was in neither the publish step\'s file list nor the artifact\'s path
    list, and nothing under `src/` or `scripts/` reads the directory back, so
    the deletion at runner teardown had no reader to fail. It is loudest on a
    night the credit cap cuts the per-event stage short: `_rows_to_freeze`
    withholds every non-bulk market from the ledger on the stated grounds that
    those rows are staged, and they were then deleted in the same run.

    The directory is READ FROM THE MODULE THAT WRITES IT rather than typed
    here, the way `test_the_purchase_workflow_names_the_directory_the_module_
    actually_writes` reads `cache_dir_for` — a hand-spelled path the code never
    writes is the most expensive defect in this repository.
    """
    from cbb_betting_lab.config import STAGING_DIR

    staged = STAGING_DIR.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
    listed = upload_paths(GAMEDAY_WORKFLOW, "card")
    assert any(path.rstrip("/") == staged for path in listed), (
        f"the gameday card job uploads {listed} and none of them is {staged!r}, where "
        "`run_gameday_card.py` writes the whole fetched board. The runner is torn down "
        "after the job, so a night of every-book quotes — including the ladder, half and "
        "prop rows the freeze deliberately withholds from the ledger — exists nowhere."
    )

    # ...and the default is what the workflow actually gets, which is only true
    # while the card step does not point the writer somewhere else.
    card = rendered(gameday_step("card"))
    assert "--staging-dir" not in card, (
        "the card step overrides --staging-dir, so the directory this test reads off "
        "`config.STAGING_DIR` is no longer the directory the run writes"
    )

    # THE OTHER HALF OF THE SAME DECISION, and it is a standing guard rather
    # than a fix: staged rows are unreviewed provider data whose only
    # protection is that they live where the card cannot read them, and
    # `card-feed` is the delivery ref a relay copies into Drive. They are
    # persisted as an artifact for exactly that reason, and a later session
    # that decides to "finish the job" by publishing them to the branch turns
    # this red.
    publish = gameday_step("publish")
    assert "data/staging" not in publish, (
        "the publish step names data/staging. Staged rows are unreviewed provider data and "
        "card-feed is the delivery ref; they are carried as an artifact and never on the feed."
    )


# --------------------------------------------------------------------------
# The capture workflow\'s fault paths, executed rather than read.
#
# `line-movement.yml` restores a store that cannot be rebuilt from a ref and
# then writes back to it, which is the gameday shape exactly — so its restore
# and publish blocks are executed the same two ways: under stubs, where the
# question is which exit code the block reaches its end with, and against a
# real scratch remote, where the question is whether an absent branch, an
# unreadable store and an unanswerable remote are told apart. The `${{ }}`
# renderer above serves both files; the capture blocks read only
# `github.repository` and the restore step\'s own outcome.
# --------------------------------------------------------------------------


def push_line_movement(root: Path, files: dict[str, str]) -> str:
    """A real orphan commit on refs/heads/line-movement in the scratch remote,
    built with the same plumbing the publish step uses. Returns its sha, so a
    test can assert the tip DID NOT MOVE — which is the only thing a refusal
    to publish actually promises.

    `files` is the whole root tree, so a tip holding no `cbb_line_movement.csv`
    and a tip holding an empty one are both expressible: the first is a branch
    that exists before anything was ever captured, the second is what a run
    killed mid-`to_csv` leaves (`stores.py` writes non-atomically), and the
    step used to print the same sentence for both.
    """
    remote = root / "remote.git"

    def blob(text: str) -> str:
        return subprocess.run(
            ["git", "-C", str(remote), "hash-object", "-w", "--stdin"],
            input=text, capture_output=True, text=True, check=True,
        ).stdout.strip()

    entries = "".join(f"100644 blob {blob(body)}\t{name}\n" for name, body in files.items())
    root_tree = subprocess.run(
        ["git", "-C", str(remote), "mktree"], input=entries, capture_output=True, text=True, check=True
    ).stdout.strip()
    commit = subprocess.run(
        ["git", "-C", str(remote), "commit-tree", root_tree, "-m", "capture"],
        capture_output=True, text=True, check=True, env={**os.environ, **GIT_IDENTITY},
    ).stdout.strip()
    subprocess.run(["git", "-C", str(remote), "update-ref", "refs/heads/line-movement", commit], check=True)
    return commit


def tip_of(root: Path, ref: str) -> str:
    """The sha the scratch remote\'s ref points at, or `""` if it has none."""
    listed = subprocess.run(
        ["git", "-C", str(root / "remote.git"), "rev-parse", "--verify", "-q", ref],
        capture_output=True, text=True,
    )
    return listed.stdout.strip()


def run_capture_block_for_real(
    root: Path,
    block: str,
    remote_url: str,
    *,
    values: dict[str, str] | None = None,
    store: str | None = None,
) -> tuple[subprocess.CompletedProcess[str], Path]:
    """One capture block, with its remote line and nothing else replaced,
    executed with real git inside a fresh checkout-shaped directory.

    `store` is the local `data/processed/cbb_line_movement.csv` the block finds
    on disk — which is what the capture step would have left behind.
    """
    assert block.count(RESTORE_REMOTE_LINE) == 1, (
        "the capture block no longer names its remote on the one line these tests replace"
    )
    block = rendered(block.replace(RESTORE_REMOTE_LINE, f'REMOTE="{remote_url}"'), values)
    workspace = root / "capture-workspace"
    if workspace.exists():
        shutil.rmtree(workspace)
    workspace.mkdir()
    subprocess.run(["git", "init", "-q", str(workspace)], check=True)
    if store is not None:
        (workspace / "data/processed").mkdir(parents=True, exist_ok=True)
        (workspace / "data/processed/cbb_line_movement.csv").write_text(store, encoding="utf-8")
    script = workspace / "run_block.sh"
    script.write_text(block, encoding="utf-8")
    environment = {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(workspace),
        "LC_ALL": "C", "GH_TOKEN": "unused", **GIT_IDENTITY,
    }
    for name in RUNNER_FILE_VARIABLES:
        target = workspace / name.lower()
        target.write_text("", encoding="utf-8")
        environment[name] = str(target)
    assert HARNESS_SHELL
    completed = subprocess.run(
        [HARNESS_SHELL, "-e", str(script)], cwd=workspace, env=environment,
        capture_output=True, text=True, timeout=120,
    )
    return completed, workspace


#: Two captures on the store the scratch remote starts from. Line count, not
#: row count: the publish step\'s floor compares `wc -l` on both sides, which
#: is the only measure available to it without parsing the CSV.
CAPTURE_STORE = (
    "captured_at,event_id,market,book,selection,american_odds\n"
    "2026-11-02T18:13:00Z,e1,spread,fanduel,home_minus_2_5,-110\n"
    "2026-11-02T18:13:00Z,e2,spread,fanduel,home_minus_6_5,-105\n"
    "2026-11-02T23:13:00Z,e1,spread,fanduel,home_minus_2_5,-112\n"
    "2026-11-02T23:13:00Z,e2,spread,fanduel,home_minus_6_5,-108\n"
)
#: What the defect produces: the restore found nothing, so the capture wrote a
#: store holding only its own rows. `stores.append`\'s shrink guard read
#: `before = 0` off the absent file and could not fire.
ONE_CAPTURE_STORE = (
    "captured_at,event_id,market,book,selection,american_odds\n"
    "2026-11-02T23:13:00Z,e1,spread,fanduel,home_minus_2_5,-112\n"
)


def test_a_failed_capture_fetch_fails_the_restore_step(tmp_path: Path) -> None:
    """The defect, under stubs: `if git fetch ...; else echo "No line-movement
    ref yet; this is the first capture."` read every failure as an absent
    branch. Executed with git failing, the block must exit non-zero, record
    `store=unreachable`, and write the refusal into the step summary — and
    never claim the branch is absent."""
    block = rendered(line_movement_step("restore"))

    failed = run_block_under_stubs(block, {"git"}, tmp_path)
    assert "git" in failed.any_failures, "git was never invoked, so nothing was tested"
    assert failed.unmodelled == [], failed
    assert failed.exit_code != 0, "the capture fetch failed and the restore step still exited 0"
    output = runner_file(tmp_path, "GITHUB_OUTPUT")
    assert "store=unreachable" in output, output
    assert "store=absent" not in output and "store=restored" not in output, output
    assert "Not published" in runner_file(tmp_path, "GITHUB_STEP_SUMMARY")

    everything = run_block_under_stubs(block, None, tmp_path)
    assert everything.exit_code != 0


def test_the_capture_restore_tells_an_absent_branch_from_a_failed_fetch(tmp_path: Path) -> None:
    """Against a real remote in all three states. Absent: the legitimate first
    capture, exit 0 and `store=absent`. Present: the store comes back byte for
    byte and `store=restored`. Unreachable: exit non-zero, `store=unreachable`,
    the refusal in the summary, and nothing on disk that a capture could append
    to and then publish over the season."""
    remote = scratch_remote(tmp_path)

    absent, workspace = run_capture_block_for_real(tmp_path, line_movement_step("restore"), remote)
    assert absent.returncode == 0, absent.stderr
    assert "store=absent" in runner_file(workspace, "GITHUB_OUTPUT")
    assert not (workspace / "data/processed/cbb_line_movement.csv").exists()
    assert runner_file(workspace, "GITHUB_STEP_SUMMARY") == ""

    push_line_movement(tmp_path, {"cbb_line_movement.csv": CAPTURE_STORE})
    present, workspace = run_capture_block_for_real(tmp_path, line_movement_step("restore"), remote)
    assert present.returncode == 0, present.stderr
    assert "store=restored" in runner_file(workspace, "GITHUB_OUTPUT")
    assert (workspace / "data/processed/cbb_line_movement.csv").read_text(encoding="utf-8") == CAPTURE_STORE

    unreachable, workspace = run_capture_block_for_real(
        tmp_path, line_movement_step("restore"), (tmp_path / "no-such-remote.git").as_uri()
    )
    assert unreachable.returncode != 0, "an unreachable remote was read as an absent branch"
    output = runner_file(workspace, "GITHUB_OUTPUT")
    assert "store=unreachable" in output and "store=absent" not in output, output
    assert "Not published" in runner_file(workspace, "GITHUB_STEP_SUMMARY")
    assert not (workspace / "data/processed/cbb_line_movement.csv").exists()
    assert "first capture" not in unreachable.stdout, (
        "a remote that could not be asked printed what a first capture prints"
    )


def test_a_ref_that_holds_no_store_is_not_one_that_could_not_be_read(tmp_path: Path) -> None:
    """Per file, the same distinction the step now makes per branch.

    A branch that exists and holds no `cbb_line_movement.csv` is the first
    capture on it. A branch whose store is there and unreadable — the empty
    blob a run killed mid-`to_csv` leaves — is not, and appending to nothing
    and publishing the result is how the season goes."""
    remote = scratch_remote(tmp_path)

    push_line_movement(tmp_path, {"latest_line_movement.md": "# no captures yet\n"})
    empty, workspace = run_capture_block_for_real(tmp_path, line_movement_step("restore"), remote)
    assert empty.returncode == 0, empty.stderr
    output = runner_file(workspace, "GITHUB_OUTPUT")
    assert "store=empty" in output and "store=unreadable" not in output, output
    assert not (workspace / "data/processed/cbb_line_movement.csv").exists()
    assert runner_file(workspace, "GITHUB_STEP_SUMMARY") == ""

    push_line_movement(tmp_path, {"cbb_line_movement.csv": ""})
    unreadable, workspace = run_capture_block_for_real(tmp_path, line_movement_step("restore"), remote)
    assert unreadable.returncode != 0, (
        "the ref holds a store this run could not read and the restore step exited 0; "
        "the capture would have appended to nothing and the publish step would have pushed it"
    )
    output = runner_file(workspace, "GITHUB_OUTPUT")
    assert "store=unreadable" in output and "store=empty" not in output, output
    assert "Not published" in runner_file(workspace, "GITHUB_STEP_SUMMARY")
    assert not (workspace / "data/processed/cbb_line_movement.csv").exists()


CAPTURE_PUBLISH_OUTCOMES = {
    "restore failed": "failure",
    "run died before restore": "skipped",
    "restore cancelled": "cancelled",
}


@pytest.mark.parametrize("case", sorted(CAPTURE_PUBLISH_OUTCOMES), ids=sorted(CAPTURE_PUBLISH_OUTCOMES))
def test_a_capture_that_did_not_restore_the_store_never_reaches_publish(tmp_path: Path, case: str) -> None:
    """The defect\'s second half. The restore step failing is only half a fix:
    the publish step runs under `if: always()`, fetches the ref AGAIN, and that
    second fetch usually succeeds — which is what made the truncated tree a
    clean fast-forward onto the real tip. With git failing, `any_failures` is
    empty only if no git command was invoked at all: the refusal came first."""
    block = rendered(
        line_movement_step("publish"), {"steps.restore.outcome": CAPTURE_PUBLISH_OUTCOMES[case]}
    )
    refused = run_block_under_stubs(block, {"git"}, tmp_path)
    assert refused.unmodelled == [], refused
    assert refused.exit_code != 0, f"{case}: the publish step ran to its end without a restored store"
    assert refused.any_failures == [], f"{case}: git was invoked before the refusal: {refused.any_failures}"
    assert "Not published" in runner_file(tmp_path, "GITHUB_STEP_SUMMARY"), f"{case}: the summary does not say why"


def test_the_capture_publish_refuses_a_tree_shorter_than_the_tip_it_would_replace(tmp_path: Path) -> None:
    """The last line of defence, executed against a real ref and a real push.

    Whatever upstream believed about its own health, a store shorter than the
    one already on the branch is a loss and not a capture: this store is
    append-only, and `stores.append` cannot make this refusal because it reads
    `before` off the local file and the failure being guarded against is the
    local file not being there. The floor is read back off the tip seconds
    before the push, so it cannot go stale.

    Both directions, because a guard that refuses everything is not a guard:
    the short tree is refused AND the remote\'s tip does not move, then a
    longer tree publishes and the branch carries it.
    """
    remote = scratch_remote(tmp_path)
    before = push_line_movement(tmp_path, {"cbb_line_movement.csv": CAPTURE_STORE})

    short, workspace = run_capture_block_for_real(
        tmp_path, line_movement_step("publish"), remote,
        values={"steps.restore.outcome": "success"}, store=ONE_CAPTURE_STORE,
    )
    assert short.returncode != 0, (
        "a one-capture store published over a tip holding four captures, as a fast-forward"
    )
    assert "Not published" in runner_file(workspace, "GITHUB_STEP_SUMMARY")
    assert tip_of(tmp_path, "refs/heads/line-movement") == before, (
        "the refusal still moved the branch; the season is what this guard is for"
    )

    grown = CAPTURE_STORE + "2026-11-03T03:13:00Z,e1,spread,fanduel,home_minus_2_5,-115\n"
    longer, workspace = run_capture_block_for_real(
        tmp_path, line_movement_step("publish"), remote,
        values={"steps.restore.outcome": "success"}, store=grown,
    )
    assert longer.returncode == 0, longer.stderr
    assert tip_of(tmp_path, "refs/heads/line-movement") != before, "a legitimate capture did not publish"
    assert published_store(tmp_path) == grown


def published_store(root: Path) -> str:
    """The store on the scratch remote's line-movement tip, decompressed.

    It is published gzipped: plain, it passed GitHub's 100 MB file limit on
    2026-11-14 and every push was refused. The plain name must be gone from
    a tree the publish step wrote, or the next push carries both."""
    remote = str(root / "remote.git")
    names = subprocess.run(
        ["git", "-C", remote, "ls-tree", "--name-only", "refs/heads/line-movement"],
        capture_output=True, text=True, check=True,
    ).stdout.split()
    assert "cbb_line_movement.csv" not in names, names
    blob = subprocess.run(
        ["git", "-C", remote, "show", "refs/heads/line-movement:cbb_line_movement.csv.gz"],
        capture_output=True, check=True,
    ).stdout
    return gzip.decompress(blob).decode("utf-8")


def push_gzipped_line_movement(root: Path, store: str) -> str:
    """A tip holding the store as the publish step now writes it."""
    remote = root / "remote.git"
    blob = subprocess.run(
        ["git", "-C", str(remote), "hash-object", "-w", "--stdin"],
        input=gzip.compress(store.encode("utf-8"), mtime=0), capture_output=True, check=True,
    ).stdout.decode().strip()
    tree = subprocess.run(
        ["git", "-C", str(remote), "mktree"], input=f"100644 blob {blob}\tcbb_line_movement.csv.gz\n",
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    commit = subprocess.run(
        ["git", "-C", str(remote), "commit-tree", tree, "-m", "capture"],
        capture_output=True, text=True, check=True, env={**os.environ, **GIT_IDENTITY},
    ).stdout.strip()
    subprocess.run(["git", "-C", str(remote), "update-ref", "refs/heads/line-movement", commit], check=True)
    return commit


def test_a_gzipped_store_restores_and_holds_the_floor(tmp_path: Path) -> None:
    """The store as it is published now: restored byte for byte, a shorter
    tree refused against it, a longer one published over it gzipped."""
    remote = scratch_remote(tmp_path)
    before = push_gzipped_line_movement(tmp_path, CAPTURE_STORE)

    restored, workspace = run_capture_block_for_real(tmp_path, line_movement_step("restore"), remote)
    assert restored.returncode == 0, restored.stderr
    assert "store=restored" in runner_file(workspace, "GITHUB_OUTPUT")
    assert (workspace / "data/processed/cbb_line_movement.csv").read_text(encoding="utf-8") == CAPTURE_STORE

    short, workspace = run_capture_block_for_real(
        tmp_path, line_movement_step("publish"), remote,
        values={"steps.restore.outcome": "success"}, store=ONE_CAPTURE_STORE,
    )
    assert short.returncode != 0, "a one-capture store published over a gzipped tip holding four"
    assert tip_of(tmp_path, "refs/heads/line-movement") == before

    grown = CAPTURE_STORE + "2026-11-03T03:13:00Z,e1,spread,fanduel,home_minus_2_5,-115\n"
    longer, workspace = run_capture_block_for_real(
        tmp_path, line_movement_step("publish"), remote,
        values={"steps.restore.outcome": "success"}, store=grown,
    )
    assert longer.returncode == 0, longer.stderr
    assert published_store(tmp_path) == grown


# --------------------------------------------------------------------------
# The self-regression suite: every rule watched failing.
# --------------------------------------------------------------------------

GOOD_WORKFLOW = """\
name: Tests
"on":
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

jobs:
  tests:
    name: Tests
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - name: Check out the repository
        uses: actions/checkout@v4
        with:
          fetch-depth: 1
          persist-credentials: false
      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: '3.12'
      - name: Byte-compile every module
        run: |
          set -euo pipefail
          for d in src scripts; do
            [ -d "$d" ] || { echo "::error::$d is missing"; exit 1; }
          done
          python -m compileall -q -f src scripts
      - name: Run the suite
        env:
          PYTHONSAFEPATH: '1'
        run: |
          set -euo pipefail
          : > "$RUNNER_TEMP/suite_started_at"
          python -m pytest -q -rs --junit-xml="$RUNNER_TEMP/junit.xml"
      - name: Gate on the results
        if: always()
        run: python scripts/check_test_results.py "$RUNNER_TEMP/junit.xml" --newer-than "$RUNNER_TEMP/suite_started_at"
      - name: Upload the test evidence
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: test-results
          path: ${{ runner.temp }}/junit.xml
          if-no-files-found: error
"""

TRIGGER_BLOCK = '"on":\n  push:\n    branches: [main]\n  pull_request:\n'
PERMISSIONS_BLOCK = "permissions:\n  contents: read\n"
JOB_HEADER = "  tests:\n    name: Tests\n    runs-on: ubuntu-latest\n"
TIMEOUT_LINE = "    timeout-minutes: 30\n"
PYTHON_VERSION_LINE = "python-version: '3.12'"
PERSIST_LINE = "          persist-credentials: false\n"
COMPILE_LINE = "python -m compileall -q -f src scripts"
COMPILE_GUARD = '            [ -d "$d" ] || { echo "::error::$d is missing"; exit 1; }\n'
SUITE_LINE = 'python -m pytest -q -rs --junit-xml="$RUNNER_TEMP/junit.xml"'
SUITE_STEP_HEADER = "      - name: Run the suite\n"
GATE_COMMAND = (
    'python scripts/check_test_results.py "$RUNNER_TEMP/junit.xml" '
    '--newer-than "$RUNNER_TEMP/suite_started_at"'
)
GATE_STEP = (
    "      - name: Gate on the results\n"
    "        if: always()\n"
    f"        run: {GATE_COMMAND}\n"
)
SUITE_MARKER_LINE = ': > "$RUNNER_TEMP/suite_started_at"'
SAFEPATH_BLOCK = "        env:\n          PYTHONSAFEPATH: '1'\n"
GATE_STEP_HEADER = "      - name: Gate on the results\n"
UPLOAD_POLICY = "if-no-files-found: error"

ALL_CHECKS = {**CORPUS_CHECKS, **GATE_CHECKS}


def mutate(anchor: str, replacement: str, text: str = GOOD_WORKFLOW) -> str:
    assert anchor in text, f"anchor no longer in the control workflow: {anchor!r}"
    return text.replace(anchor, replacement, 1)


def gate_block(*lines: str) -> str:
    body = "".join(f"          {line}\n" for line in lines)
    return mutate(f"        run: {GATE_COMMAND}\n", "        run: |\n" + body)


def mkdir(path: Path) -> Path:
    """`path` as a directory that exists. `workflow()` writes INTO the
    directory it is handed and does not create it, so a test that wants two
    mutated copies under one `tmp_path` has to make the parents itself."""
    path.mkdir(parents=True, exist_ok=True)
    return path


def workflow(tmp_path: Path, text: str, name: str = TESTS_WORKFLOW) -> Path:
    path = tmp_path / name
    path.write_text(text, encoding="utf-8")
    return path


def assert_rejects(check: Callable[[Path], None], path: Path) -> None:
    with pytest.raises(AssertionError):
        check(path)


def rejection_message(check: Callable[[Path], None], path: Path) -> str:
    """The text of the assertion `check` fails `path` with.

    A rule made of several scans, any one of which would refuse the same
    file, has assertions no mutation can reach: delete one and a broader one
    still catches it, so the deleted line was never load-bearing. Asking
    WHICH scan fired makes each of them a thing a test can lose.
    """
    with pytest.raises(AssertionError) as raised:
        check(path)
    return str(raised.value)


@pytest.mark.parametrize("rule", sorted(ALL_CHECKS), ids=sorted(ALL_CHECKS))
def test_the_control_workflow_passes_every_rule(tmp_path: Path, rule: str) -> None:
    """Without this, a rejection could be coming from a typo in the YAML."""
    ALL_CHECKS[rule](workflow(tmp_path, GOOD_WORKFLOW))


PROOFS = {
    "parses_and_declares_a_trigger": "test_a_workflow_with_no_trigger_is_rejected",
    "no_trigger_is_path_filtered": "test_a_paths_filter_is_rejected",
    "permissions_are_declared_and_writers_are_the_closed_set": "test_an_undeclared_writer_is_rejected",
    "git_pushes_target_the_declared_ref_and_never_force": "test_a_push_to_the_wrong_ref_or_a_force_push_is_rejected",
    "no_workflow_stages_a_working_tree_wholesale": "test_git_add_is_rejected_wherever_it_sits_on_the_line",
    "the_secrets_context_reaches_only_an_env_mapping": "test_a_secret_outside_an_env_mapping_is_rejected",
    "the_required_workflow_holds_no_secret_at_all": "test_a_secret_in_the_required_workflows_env_is_rejected",
    "the_credential_is_never_spelled_onto_a_command_line": "test_a_dereferenced_credential_is_rejected",
    "credit_spending_workflows_carry_no_cron": "test_a_cron_on_a_spending_workflow_is_rejected",
    "every_script_a_workflow_runs_exists": "test_a_missing_script_is_rejected",
    "python_version_is_pinned_to_an_exact_minor": "test_an_unpinned_python_version_is_rejected",
    "job_timeouts_are_within_githubs_ceiling": "test_a_timeout_above_githubs_ceiling_is_rejected",
    "no_step_or_job_continues_on_error": "test_continue_on_error_is_rejected",
    "no_gate_workflow_binds_a_credential": "test_an_env_bound_credential_is_rejected",
    "permissions_are_read_only": "test_write_permissions_on_a_gate_are_rejected",
    "checkout_never_persists_credentials": "test_a_credential_persisting_checkout_is_rejected",
    "every_piped_run_block_sets_pipefail": "test_a_pipeline_without_pipefail_is_rejected",
    "no_run_block_swallows_a_failure": "test_a_swallowed_failure_is_rejected",
    "the_suite_is_never_narrowed": "test_a_narrowing_pytest_flag_is_rejected",
    "every_upload_fails_when_there_is_nothing_to_upload": "test_a_warning_upload_policy_is_rejected",
    "the_suite_and_the_gate_are_both_present": "test_echo_in_place_of_pytest_is_rejected",
    "the_gate_reads_the_evidence_this_run_wrote": "test_a_planted_junit_file_is_rejected",
    "no_workflow_overrides_the_shell": "test_a_custom_shell_is_rejected",
    "no_condition_disables_the_chain": "test_a_condition_on_the_chain_is_rejected",
    "the_byte_compile_step_fails_on_a_missing_directory": "test_a_byte_compile_step_that_tolerates_a_missing_directory_is_rejected",
    "the_required_check_is_pinned": "test_a_renamed_or_hollowed_required_check_is_rejected",
    "the_policy_gate_runs_unconditionally": "test_a_condition_that_skips_the_policy_gate_is_rejected",
    "only_the_receipt_checker_writes_the_gates_job_summary": "test_a_step_that_writes_the_job_summary_beside_the_checker_is_rejected",
    "the_suite_line_carries_only_whitelisted_arguments": "test_an_argument_that_is_not_on_the_whitelist_is_rejected",
    "the_gate_line_is_pinned_as_a_whole_command": "test_a_gate_line_that_only_contains_the_gate_is_rejected",
    "the_gate_step_really_runs_the_gate": "test_a_gate_step_that_never_invokes_the_gate_is_rejected",
    "the_suite_step_disables_the_path_shadows": "test_a_suite_step_without_pythonsafepath_is_rejected",
}


def test_every_rule_has_a_case_that_proves_it_fires() -> None:
    unproven = sorted(set(ALL_CHECKS) - set(PROOFS))
    assert not unproven, f"rules with no synthetic case proving they fire: {unproven}"
    missing = sorted(n for n in PROOFS.values() if n not in globals())
    assert not missing, f"named proofs that do not exist: {missing}"


def test_a_workflow_with_no_trigger_is_rejected(tmp_path: Path) -> None:
    assert_rejects(check_parses_and_declares_a_trigger, workflow(tmp_path, mutate(TRIGGER_BLOCK, "")))
    for text in ("- not: a workflow\n", "just a string\n", ""):
        assert_rejects(check_parses_and_declares_a_trigger, workflow(tmp_path, text))


def test_a_paths_filter_is_rejected(tmp_path: Path) -> None:
    for spelling in (
        '"on":\n  push:\n    paths:\n      - src/**\n  pull_request:\n',
        "on:\n  push:\n  pull_request:\n    paths-ignore:\n      - docs/**\n",
    ):
        path = workflow(tmp_path, mutate(TRIGGER_BLOCK, spelling))
        assert_rejects(check_no_trigger_is_path_filtered, path)


def test_an_undeclared_writer_is_rejected(tmp_path: Path) -> None:
    assert_rejects(
        check_permissions_are_declared_and_writers_are_the_closed_set,
        workflow(tmp_path, mutate("  contents: read", "  contents: write")),
    )
    # ...at job level too, which a top-level-only read never saw.
    assert_rejects(
        check_permissions_are_declared_and_writers_are_the_closed_set,
        workflow(tmp_path, mutate(JOB_HEADER, JOB_HEADER + "    permissions:\n      contents: write\n")),
    )
    assert_rejects(
        check_permissions_are_declared_and_writers_are_the_closed_set,
        workflow(tmp_path, mutate(PERMISSIONS_BLOCK, "")),
    )
    # A declared writer that holds no write is a writer that cannot do its job.
    assert_rejects(
        check_permissions_are_declared_and_writers_are_the_closed_set,
        workflow(tmp_path, GOOD_WORKFLOW, "line-movement.yml"),
    )


@pytest.mark.parametrize(
    "push",
    [
        "git push origin HEAD:refs/heads/main",
        "cd out && git push origin HEAD:refs/heads/main",
        "git  push origin HEAD:refs/heads/card-feed --force",
        "git push -f origin HEAD:refs/heads/card-feed",
        "git push origin +HEAD:refs/heads/card-feed",
        "git push --force-with-lease origin HEAD:refs/heads/card-feed",
        "git push origin",
    ],
)
def test_a_push_to_the_wrong_ref_or_a_force_push_is_rejected(tmp_path: Path, push: str) -> None:
    text = mutate("  contents: read", "  contents: write")
    text = mutate(f"        run: {GATE_COMMAND}\n", f"        run: |\n          {push}\n", text)
    assert_rejects(check_git_pushes_target_the_declared_ref_and_never_force, workflow(tmp_path, text, "cbb-gameday-refresh.yml"))
    # The same push from a workflow that is not a writer at all.
    assert_rejects(check_git_pushes_target_the_declared_ref_and_never_force, workflow(tmp_path, text, "provider-quota.yml"))


def test_the_declared_push_is_accepted(tmp_path: Path) -> None:
    text = mutate("  contents: read", "  contents: write")
    text = mutate(f"        run: {GATE_COMMAND}\n", "        run: |\n          git push origin HEAD:refs/heads/card-feed\n", text)
    check_git_pushes_target_the_declared_ref_and_never_force(workflow(tmp_path, text, "cbb-gameday-refresh.yml"))


@pytest.mark.parametrize("line", ["git add -A", "git add .", "cd data && git add outputs/", "true && git add x.md"])
def test_git_add_is_rejected_wherever_it_sits_on_the_line(tmp_path: Path, line: str) -> None:
    assert_rejects(
        check_no_workflow_stages_a_working_tree_wholesale,
        workflow(tmp_path, mutate(f"        run: {GATE_COMMAND}\n", f"        run: |\n          {line}\n")),
    )
    check_no_workflow_stages_a_working_tree_wholesale(
        workflow(tmp_path, mutate(f"        run: {GATE_COMMAND}\n", "        run: git add --dry-run x\n"), "dry.yml")
    )


@pytest.mark.parametrize(
    "accessor",
    [
        "${{ secrets.CBB_ODDS_API_KEY }}",
        "${{ secrets['CBB_ODDS_API_KEY'] }}",
        "${{ toJSON(secrets) }}",
        "${{ SECRETS.X }}",
        "${{ secrets }}",
    ],
)
def test_a_secret_outside_an_env_mapping_is_rejected(tmp_path: Path, accessor: str) -> None:
    # On a command line...
    assert_rejects(
        check_the_secrets_context_reaches_only_an_env_mapping,
        workflow(tmp_path, mutate(GATE_COMMAND, f"python x.py --key {accessor}")),
    )
    # ...as a `with:` input...
    assert_rejects(
        check_the_secrets_context_reaches_only_an_env_mapping,
        workflow(tmp_path, mutate("          fetch-depth: 1\n", f"          fetch-depth: 1\n          token: {accessor}\n")),
    )
    # ...and inside an env mapping it is accepted, which is the accepting
    # direction that keeps the operational workflows legal.
    check_the_secrets_context_reaches_only_an_env_mapping(
        workflow(tmp_path, mutate(GATE_STEP_HEADER, GATE_STEP_HEADER + f"        env:\n          CBB_ODDS_API_KEY: {accessor}\n"), "ok.yml")
    )


def test_secrets_inherit_is_rejected(tmp_path: Path) -> None:
    assert_rejects(
        check_the_secrets_context_reaches_only_an_env_mapping,
        workflow(tmp_path, mutate("jobs:\n", "jobs:\n  called:\n    uses: ./.github/workflows/other.yml\n    secrets: inherit\n")),
    )


@pytest.mark.parametrize(
    "line",
    ['python x.py "$CBB_ODDS_API_KEY"', "curl -H \"x: ${CBBD_API_KEY}\" u", "echo $CBB_ODDS_API_KEY"],
)
def test_a_dereferenced_credential_is_rejected(tmp_path: Path, line: str) -> None:
    assert_rejects(
        check_the_credential_is_never_spelled_onto_a_command_line,
        workflow(tmp_path, mutate(f"        run: {GATE_COMMAND}\n", f"        run: |\n          {line}\n")),
    )
    check_the_credential_is_never_spelled_onto_a_command_line(
        workflow(tmp_path, mutate(f"        run: {GATE_COMMAND}\n", '        run: |\n          if [ -z "${CBB_ODDS_API_KEY:-}" ]; then echo "CBB_ODDS_API_KEY is not set"; exit 1; fi\n'), "ok.yml")
    )


def test_a_cron_on_a_spending_workflow_is_rejected(tmp_path: Path) -> None:
    text = mutate(TRIGGER_BLOCK, '"on":\n  workflow_dispatch:\n  schedule:\n    - cron: "0 9 * * *"\n')
    for name in NO_CRON_WORKFLOWS:
        assert_rejects(check_credit_spending_workflows_carry_no_cron, workflow(tmp_path, text, name))
    check_credit_spending_workflows_carry_no_cron(workflow(tmp_path, text, "line-movement.yml"))


def test_a_missing_script_is_rejected(tmp_path: Path) -> None:
    assert_rejects(
        check_every_script_a_workflow_runs_exists,
        workflow(tmp_path, mutate(GATE_COMMAND, "python scripts/this_script_does_not_exist.py")),
    )


@pytest.mark.parametrize("version", ["3.10", "'3.x'", "'latest'", "'3'", "'3.12.1'", "3"])
def test_an_unpinned_python_version_is_rejected(tmp_path: Path, version: str) -> None:
    assert_rejects(check_python_version_is_pinned_to_an_exact_minor, workflow(tmp_path, mutate(PYTHON_VERSION_LINE, f"python-version: {version}")))


@pytest.mark.parametrize("declared", ["1440", "361", "0", "-30", "'360'", "abc", "true"])
def test_a_timeout_above_githubs_ceiling_is_rejected(tmp_path: Path, declared: str) -> None:
    assert_rejects(
        check_job_timeouts_are_within_githubs_ceiling,
        workflow(tmp_path, mutate(TIMEOUT_LINE, f"    timeout-minutes: {declared}\n")),
    )


@pytest.mark.parametrize("declared", ["360", "30", "1"])
def test_a_timeout_within_githubs_ceiling_is_accepted(tmp_path: Path, declared: str) -> None:
    check_job_timeouts_are_within_githubs_ceiling(
        workflow(tmp_path, mutate(TIMEOUT_LINE, f"    timeout-minutes: {declared}\n"), "ok.yml")
    )


def test_continue_on_error_is_rejected(tmp_path: Path) -> None:
    assert_rejects(check_no_step_or_job_continues_on_error, workflow(tmp_path, mutate(GATE_STEP_HEADER, GATE_STEP_HEADER + "        continue-on-error: true\n")))
    assert_rejects(check_no_step_or_job_continues_on_error, workflow(tmp_path, mutate(JOB_HEADER, JOB_HEADER + "    continue-on-error: true\n")))
    assert_rejects(check_the_required_check_is_pinned, workflow(tmp_path, mutate(SUITE_STEP_HEADER, SUITE_STEP_HEADER + "        continue-on-error: true\n")))


@pytest.mark.parametrize("credential", sorted(CREDENTIAL_NAMES))
def test_an_env_bound_credential_is_rejected(tmp_path: Path, credential: str) -> None:
    assert_rejects(check_no_gate_workflow_binds_a_credential, workflow(tmp_path, mutate(GATE_STEP_HEADER, GATE_STEP_HEADER + f"        env:\n          {credential}: ''\n")))


def test_write_permissions_on_a_gate_are_rejected(tmp_path: Path) -> None:
    assert_rejects(check_permissions_are_read_only, workflow(tmp_path, mutate("  contents: read", "  contents: write")))


def test_a_credential_persisting_checkout_is_rejected(tmp_path: Path) -> None:
    assert_rejects(check_checkout_never_persists_credentials, workflow(tmp_path, mutate(PERSIST_LINE, "")))
    assert_rejects(check_checkout_never_persists_credentials, workflow(tmp_path, mutate(PERSIST_LINE, "          persist-credentials: true\n")))


def test_a_pipeline_without_pipefail_is_rejected(tmp_path: Path) -> None:
    assert_rejects(check_every_piped_run_block_sets_pipefail, workflow(tmp_path, gate_block(f'{GATE_COMMAND} | tee "$RUNNER_TEMP/gate.txt"')))
    assert_rejects(check_every_piped_run_block_sets_pipefail, workflow(tmp_path, gate_block("set -euo pipefail", "set +o pipefail", f"{GATE_COMMAND} | tee x")))
    assert_rejects(check_every_piped_run_block_sets_pipefail, workflow(tmp_path, gate_block("echo 'set -o pipefail'", f"{GATE_COMMAND} | tee x")))
    check_every_piped_run_block_sets_pipefail(workflow(tmp_path, gate_block("set -euo pipefail", f"{GATE_COMMAND} | tee x"), "ok.yml"))


SWALLOWS = {
    "or-true": [f"{GATE_COMMAND} || true"],
    "or-colon": [f"{GATE_COMMAND} || :"],
    "or-echo": [f"{GATE_COMMAND} || echo 'no junit'"],
    "or-exit-0": [f"{GATE_COMMAND} || exit 0"],
    "or-brace-exit-0": [f"{GATE_COMMAND} || {{ echo 'nothing to gate'; exit 0; }}"],
    "or-bin-true": [f"{GATE_COMMAND} || /bin/true"],
    "exit-belongs-to-another-or-list": [f"test -f x || {{ echo 'no file'; exit 1; }}; {GATE_COMMAND} || true"],
    "exit-inside-a-quoted-message": [f'{GATE_COMMAND} || echo "gate failed; will exit 1 later"'],
    "if-not-then": [f"if ! {GATE_COMMAND}; then echo '::warning::no junit'; fi"],
    "if-then-else": [f"if {GATE_COMMAND}; then echo ok; else echo 'no junit'; fi"],
    "while-not": [f"while ! {GATE_COMMAND}; do break; done"],
    "bang-prefix": [f"! {GATE_COMMAND}"],
    "set-plus-e": ["set +e", GATE_COMMAND],
    "set-plus-o-pipefail": ["set -euo pipefail", "set +o pipefail", GATE_COMMAND],
    "trap-err-exit-0": ["trap 'exit 0' ERR", GATE_COMMAND],
    "shell-function": [f"gate() {{ {GATE_COMMAND}; }}", "gate || true"],
    "status-captured": [f"{GATE_COMMAND} && rc=0 || rc=$?", 'echo "the gate said $rc"'],
    "process-substitution": ["set -euo pipefail", f"cat < <({GATE_COMMAND})"],
    "background-then-wait": [f"{GATE_COMMAND} &", "wait"],
    "detached-setsid": [f"setsid {GATE_COMMAND}"],
}


@pytest.mark.parametrize("case", sorted(SWALLOWS), ids=sorted(SWALLOWS))
def test_a_swallowed_failure_is_rejected(tmp_path: Path, case: str) -> None:
    assert_rejects(check_no_run_block_swallows_a_failure, workflow(tmp_path, gate_block(*SWALLOWS[case])))


def test_the_executed_rule_catches_what_no_or_list_pattern_can_see(tmp_path: Path) -> None:
    """None of these contains `||`, and every one exits 0 under `bash -e`
    where the house idiom exits 1. The textual nets are shown SILENT on each,
    which is what makes them evidence about the executed rule."""
    for lines in (
        [f"if ! {GATE_COMMAND}; then echo '::warning::no junit'; fi"],
        [f"if {GATE_COMMAND}; then echo ok; else echo 'no junit'; fi"],
        ["trap 'exit 0' ERR", GATE_COMMAND],
        ["set +e", GATE_COMMAND],
    ):
        block = "\n".join(lines) + "\n"
        for line in commands(block):
            assert not OR_LIST.search(line)
            assert not unguarded_or_branches(line)
        assert swallow_findings(block), f"executing {block!r} under stubs did not reveal the swallow"


def test_the_legitimate_failure_path_is_accepted(tmp_path: Path) -> None:
    legitimate = f"{GATE_COMMAND} || {{ echo '::error::the gate failed'; exit 1; }}"
    assert unguarded_or_branches(legitimate) == []
    assert swallow_findings(f"set -euo pipefail\n{legitimate}\n") == []
    check_no_run_block_swallows_a_failure(workflow(tmp_path, gate_block("set -euo pipefail", legitimate)))
    check_no_run_block_swallows_a_failure(
        workflow(tmp_path, gate_block("set -euo pipefail", 'if [ -n "${A:-}" ] || [ -n "${B:-}" ]; then', "  echo '::error::x'", "  exit 1", "fi", legitimate), "cond.yml")
    )


def test_nothing_real_runs_under_the_stub_harness(tmp_path: Path) -> None:
    block = "python -c \"open('pwned', 'w').write('x')\"\ntouch also-pwned\n/bin/sh -c 'touch third'\n"
    result = run_block_under_stubs(block, None, tmp_path)
    assert result.unmodelled == [], f"a command reached the shell without a stub: {result.unmodelled} ({result.stderr!r})"
    for name in ("pwned", "also-pwned", "third"):
        assert not (tmp_path / name).exists(), f"{name} was really created"
    escaped = run_block_under_stubs("PATH=/usr/bin:/bin\ntouch escaped\n", None, tmp_path)
    assert escaped.exit_code != 0 and not (tmp_path / "escaped").exists()


def test_the_stub_harness_reports_a_command_it_could_not_model(tmp_path: Path) -> None:
    result = run_block_under_stubs('GATE="python scripts/check_test_results.py"\neval "$GATE" || true\n', None, tmp_path)
    assert result.unmodelled, f"an unstubbed command ran and the harness did not notice: {result!r}"


def test_the_stub_harness_distinguishes_a_top_level_failure(tmp_path: Path) -> None:
    top_level = run_block_under_stubs("git status\n", None, tmp_path)
    assert top_level.top_level_failures == ["git"] and top_level.exit_code != 0
    substituted = run_block_under_stubs('echo "$(git status)"\n', None, tmp_path)
    assert substituted.top_level_failures == [] and substituted.exit_code == 0


def test_the_stub_harness_honours_the_requested_failure_set(tmp_path: Path) -> None:
    block = "alpha\nbeta || true\n"
    assert run_block_under_stubs(block, None, tmp_path).exit_code != 0
    only_beta = run_block_under_stubs(block, {"beta"}, tmp_path)
    assert only_beta.exit_code == 0 and only_beta.top_level_failures == ["beta"]
    assert run_block_under_stubs(block, set(), tmp_path).exit_code == 0
    assert swallow_findings(block)


def test_commands_joins_the_shapes_bash_joins() -> None:
    assert commands("a \\\nb") == ["a b"]
    assert commands("a ||\nb") == ["a || b"]
    assert commands("a &&\nb") == ["a && b"]
    assert commands("a |\nb") == ["a | b"]
    assert commands("# a comment\nreal") == ["real"]
    assert simple_commands("cd x && git push origin HEAD:refs/heads/y") == [["cd", "x"], ["git", "push", "origin", "HEAD:refs/heads/y"]]


NARROWING_FLAGS = [
    "-x", "-xq", "-k", "-m", "-qk", "--exitfirst", "--maxfail=1", "--ignore=tests/test_workflows.py",
    "--ignore-glob=tests/test_*.py", "--deselect=tests/test_workflows.py::test_x", "--collect-only", "--co",
    "--last-failed", "--lf", "--stepwise", "--sw", "--stepwise-skip", "--sw-skip", "--stepwise-reset", "--sw-reset",
    "--override-ini=testpaths=tests/test_x.py", "-o", "-qo", "--config-file=ci.ini", "-cci.ini", "-qcci.ini",
    "--confcutdir=tests", "--runxfail",
]


@pytest.mark.parametrize("flag", NARROWING_FLAGS)
def test_a_narrowing_pytest_flag_is_rejected(tmp_path: Path, flag: str) -> None:
    assert_rejects(check_the_suite_is_never_narrowed, workflow(tmp_path, mutate(SUITE_LINE, f'python -m pytest -q -rs {flag} --junit-xml="$RUNNER_TEMP/junit.xml"')))


def test_every_banned_flag_is_in_the_set_that_is_proved_to_fire() -> None:
    proved = {a.split("=", 1)[0] for a in NARROWING_FLAGS}
    unproved = sorted(f for f in NARROWING_PYTEST_LONG_FLAGS if f not in proved)
    assert not unproved, f"flags banned with no case proving the ban fires: {unproved}"


@pytest.mark.parametrize("flag", ["-q", "-rs", "-vv", "--tb=short", "--durations=10", "--failed-first"])
def test_a_non_narrowing_pytest_flag_is_accepted(tmp_path: Path, flag: str) -> None:
    check_the_suite_is_never_narrowed(workflow(tmp_path, mutate(SUITE_LINE, f'python -m pytest -q -rs {flag} --junit-xml="$RUNNER_TEMP/junit.xml"')))


@pytest.mark.parametrize("positional", ["tests/test_workflows.py", "tests", "tests/test_x.py::test_one", "tests/test_no_secrets_committed.py tests/test_contract_strings.py", "./tests/"])
def test_a_positional_selection_is_rejected(tmp_path: Path, positional: str) -> None:
    assert_rejects(check_the_suite_is_never_narrowed, workflow(tmp_path, mutate(SUITE_LINE, f'python -m pytest -q -rs {positional} --junit-xml="$RUNNER_TEMP/junit.xml"')))


def test_a_narrowing_flag_behind_a_backslash_continuation_is_rejected(tmp_path: Path) -> None:
    continued = 'python -m pytest -q -rs \\\n            -k "not slow" \\\n            --junit-xml="$RUNNER_TEMP/junit.xml"'
    path = workflow(tmp_path, mutate(SUITE_LINE, continued))
    lines = [line for _, line in pytest_lines(load(path))]
    assert lines and "-k" in pytest_arguments(lines[0])
    assert_rejects(check_the_suite_is_never_narrowed, path)


def test_pytest_addopts_in_an_env_mapping_is_rejected(tmp_path: Path) -> None:
    for placement, text in (
        ("step", mutate(SAFEPATH_BLOCK, SAFEPATH_BLOCK + "          PYTEST_ADDOPTS: '-x'\n")),
        ("job", mutate(JOB_HEADER, JOB_HEADER + "    env:\n      PYTEST_ADDOPTS: '-k gate'\n")),
        ("workflow", mutate(PERMISSIONS_BLOCK, PERMISSIONS_BLOCK + "\nenv:\n  PYTEST_ADDOPTS: '--collect-only'\n")),
    ):
        assert_rejects(check_the_suite_is_never_narrowed, workflow(tmp_path, text, f"addopts-{placement}.yml"))


@pytest.mark.parametrize("line", ['echo "PYTEST_ADDOPTS=-x" >> "$GITHUB_ENV"', "export PYTEST_ADDOPTS=--collect-only", "PYTEST_ADDOPTS='-k gate' python -m pytest -q"], ids=["github-env", "export", "prefix"])
def test_pytest_addopts_set_from_the_shell_is_rejected(tmp_path: Path, line: str) -> None:
    assert_rejects(check_the_suite_is_never_narrowed, workflow(tmp_path, mutate(f"        run: {GATE_COMMAND}\n", f"        run: |\n          {line}\n")))


def test_a_warning_upload_policy_is_rejected(tmp_path: Path) -> None:
    for policy in ("warn", "ignore"):
        assert_rejects(check_every_upload_fails_when_there_is_nothing_to_upload, workflow(tmp_path, mutate(UPLOAD_POLICY, f"if-no-files-found: {policy}")))
    assert_rejects(check_every_upload_fails_when_there_is_nothing_to_upload, workflow(tmp_path, mutate("          " + UPLOAD_POLICY + "\n", "")))


def test_echo_in_place_of_pytest_is_rejected(tmp_path: Path) -> None:
    """The suite replaced by an echo: the gate is still there, so the pairing
    rule fires; and the required-check rule fires because the job runs no
    pytest at all."""
    hollow = workflow(tmp_path, mutate(SUITE_LINE, "echo 'the suite runs somewhere else now'"))
    assert_rejects(check_the_suite_and_the_gate_are_both_present, hollow)
    assert_rejects(check_the_required_check_is_pinned, hollow)
    # ...and the gate deleted outright, which every loop-shaped rule passes.
    no_gate = workflow(tmp_path, mutate(GATE_STEP, ""))
    assert_rejects(check_the_suite_and_the_gate_are_both_present, no_gate)
    assert_rejects(check_the_required_check_is_pinned, no_gate)


def test_a_job_delegated_to_a_reusable_workflow_is_rejected(tmp_path: Path) -> None:
    delegated = 'name: Tests\n"on": [push, pull_request]\npermissions:\n  contents: read\njobs:\n  tests:\n    name: Tests\n    uses: ./.github/workflows/reusable.yml\n'
    path = workflow(tmp_path, delegated)
    assert_rejects(check_the_suite_and_the_gate_are_both_present, path)
    assert_rejects(check_the_required_check_is_pinned, path)


@pytest.mark.parametrize(
    "planted",
    [
        'cp fixtures/green.xml "$RUNNER_TEMP/junit.xml"',
        'tee "$RUNNER_TEMP/junit.xml" < fixtures/green.xml',
        'cat fixtures/green.xml > "$RUNNER_TEMP/junit.xml"',
        'cp fixtures/green.xml "${RUNNER_TEMP}/junit.xml"',
    ],
)
def test_a_planted_junit_file_is_rejected(tmp_path: Path, planted: str) -> None:
    assert_rejects(
        check_the_gate_reads_the_evidence_this_run_wrote,
        workflow(tmp_path, mutate(GATE_STEP, f"      - name: Refresh the evidence\n        run: {planted}\n" + GATE_STEP)),
    )


@pytest.mark.parametrize(
    "gate",
    ["python scripts/check_test_results.py tests/fixtures/green.xml", 'python scripts/check_test_results.py "$RUNNER_TEMP/other.xml"', "python scripts/check_test_results.py", 'python vendor/check_test_results.py "$RUNNER_TEMP/junit.xml"'],
    ids=["tracked-fixture", "another-path", "no-argument", "vendored-copy"],
)
def test_a_gate_pointed_away_from_this_run_is_rejected(tmp_path: Path, gate: str) -> None:
    assert_rejects(check_the_gate_reads_the_evidence_this_run_wrote, workflow(tmp_path, mutate(GATE_COMMAND, gate)))


@pytest.mark.parametrize("suite", ["python -m pytest -q -rs", 'python -m pytest -q -rs --junit-xml="$RUNNER_TEMP/other.xml"'], ids=["no-junit-flag", "different-path"])
def test_a_suite_that_does_not_write_the_gated_file_is_rejected(tmp_path: Path, suite: str) -> None:
    assert_rejects(check_the_gate_reads_the_evidence_this_run_wrote, workflow(tmp_path, mutate(SUITE_LINE, suite)))


def test_the_evidence_rule_accepts_the_other_spelling_of_the_same_path(tmp_path: Path) -> None:
    braced = mutate(SUITE_LINE, 'python -m pytest -q -rs --junit-xml="${RUNNER_TEMP}/junit.xml"').replace(GATE_COMMAND, GATE_COMMAND.replace("$RUNNER_TEMP", "${RUNNER_TEMP}"))
    check_the_gate_reads_the_evidence_this_run_wrote(workflow(tmp_path, braced))


SHELL_PLACEMENTS: dict[str, Callable[[str], str]] = {
    "step": lambda v: mutate(GATE_STEP_HEADER, GATE_STEP_HEADER + f"        shell: {v}\n"),
    "job-defaults": lambda v: mutate(JOB_HEADER, JOB_HEADER + f"    defaults:\n      run:\n        shell: {v}\n"),
    "workflow-defaults": lambda v: mutate(PERMISSIONS_BLOCK, PERMISSIONS_BLOCK + f"\ndefaults:\n  run:\n    shell: {v}\n"),
}


@pytest.mark.parametrize("placement", sorted(SHELL_PLACEMENTS))
@pytest.mark.parametrize("value", ["bash {0}", "/bin/bash {0}", "bash -c {0}", "pwsh", "python", "sh {0}", "Bash"])
def test_a_custom_shell_is_rejected(tmp_path: Path, placement: str, value: str) -> None:
    path = workflow(tmp_path, SHELL_PLACEMENTS[placement](value), "shell.yml")
    assert_rejects(check_no_workflow_overrides_the_shell, path)
    if placement != "step":
        assert_rejects(check_the_required_check_is_pinned, workflow(tmp_path, SHELL_PLACEMENTS[placement](value)))


@pytest.mark.parametrize("placement", sorted(SHELL_PLACEMENTS))
@pytest.mark.parametrize("value", ["bash", "sh"])
def test_the_bare_shell_keywords_are_accepted(tmp_path: Path, placement: str, value: str) -> None:
    check_no_workflow_overrides_the_shell(workflow(tmp_path, SHELL_PLACEMENTS[placement](value), "shell-ok.yml"))


@pytest.mark.parametrize("condition", ["false", "${{ false }}", "github.event_name == 'schedule'", "${{ !cancelled() && false }}", "success() && false"])
def test_a_condition_on_the_chain_is_rejected(tmp_path: Path, condition: str) -> None:
    gated = mutate("        if: always()\n        run: python scripts/check_test_results.py", f"        if: {condition}\n        run: python scripts/check_test_results.py")
    assert_rejects(check_no_condition_disables_the_chain, workflow(tmp_path, gated))
    assert_rejects(check_the_required_check_is_pinned, workflow(tmp_path, gated))
    suite = mutate(SUITE_STEP_HEADER, SUITE_STEP_HEADER + f"        if: {condition}\n")
    assert_rejects(check_no_condition_disables_the_chain, workflow(tmp_path, suite))
    job = mutate(JOB_HEADER, JOB_HEADER + f"    if: {condition}\n")
    assert_rejects(check_no_condition_disables_the_chain, workflow(tmp_path, job))
    assert_rejects(check_the_required_check_is_pinned, workflow(tmp_path, job))


def test_always_is_the_one_condition_the_chain_may_carry_and_the_suite_carries_none(tmp_path: Path) -> None:
    check_no_condition_disables_the_chain(workflow(tmp_path, GOOD_WORKFLOW))
    # `always()` on the SUITE step is refused by the pin: the suite runs
    # unconditionally, and an always() there would be an `if:` to edit later.
    assert_rejects(check_the_required_check_is_pinned, workflow(tmp_path, mutate(SUITE_STEP_HEADER, SUITE_STEP_HEADER + "        if: always()\n")))


@pytest.mark.parametrize(
    "compile_block",
    [
        "python -m compileall -q -f src scripts",
        "set -euo pipefail\npython -m compileall -q -f src scripts",
        'set -euo pipefail\nfor d in src scripts; do\n  [ -d "$d" ] || { echo "::error::$d is missing"; exit 1; }\ndone\npython -m compileall -q src scripts',
        'set -euo pipefail\nfor d in src scripts; do\n  [ -d "$d" ] || echo "::warning::$d is missing"\ndone\npython -m compileall -q -f src scripts',
    ],
    ids=["no-guard", "no-guard-with-set-e", "no-force", "guard-that-warns"],
)
def test_a_byte_compile_step_that_tolerates_a_missing_directory_is_rejected(tmp_path: Path, compile_block: str) -> None:
    """Measured: `python -m compileall -q src` exits 0 when src/ does not
    exist. A guard that only warns, or no guard, passes a repository whose
    source tree was moved."""
    body = "".join(f"          {line}\n" for line in compile_block.splitlines())
    text = mutate(
        "        run: |\n          set -euo pipefail\n          for d in src scripts; do\n" + COMPILE_GUARD + "          done\n          " + COMPILE_LINE + "\n",
        "        run: |\n" + body,
    )
    assert_rejects(check_the_byte_compile_step_fails_on_a_missing_directory, workflow(tmp_path, text))


def test_compileall_really_exits_zero_on_a_missing_path(tmp_path: Path) -> None:
    """The measurement the rule rests on, kept as a test."""
    import sys

    result = subprocess.run([sys.executable, "-m", "compileall", "-q", str(tmp_path / "never")], capture_output=True)
    assert result.returncode == 0, "compileall now fails on a missing path; the executed rule is redundant and this docstring is stale"


def test_a_workflow_without_a_byte_compile_step_is_rejected(tmp_path: Path) -> None:
    text = mutate("      - name: Byte-compile every module\n        run: |\n          set -euo pipefail\n          for d in src scripts; do\n" + COMPILE_GUARD + "          done\n          " + COMPILE_LINE + "\n", "")
    assert_rejects(check_the_byte_compile_step_fails_on_a_missing_directory, workflow(tmp_path, text))


@pytest.mark.parametrize(
    "mutation",
    [
        ("    name: Tests\n", "    name: Test Suite\n"),
        ("    name: Tests\n", ""),
        ("    runs-on: ubuntu-latest\n", "    runs-on: windows-latest\n"),
        ("    runs-on: ubuntu-latest\n", "    runs-on: ubuntu-latest\n    strategy:\n      matrix:\n        python: ['3.12']\n"),
        (SUITE_STEP_HEADER, SUITE_STEP_HEADER + "        working-directory: tests/unit\n"),
        (TRIGGER_BLOCK, '"on":\n  push:\n    branches: [main]\n'),
        (TRIGGER_BLOCK, '"on":\n  push:\n    branches: [main]\n  pull_request:\n    branches: [main]\n'),
        (TRIGGER_BLOCK, '"on":\n  push:\n    branches: [main]\n  pull_request:\n    paths: [src/**]\n'),
        (TRIGGER_BLOCK, '"on":\n  pull_request:\n'),
        ("name: Tests\n", "name: CI\n"),
    ],
    ids=["renamed-job", "unnamed-job", "windows", "matrix", "working-directory", "no-pull-request", "pr-branches", "pr-paths", "no-push", "renamed-workflow"],
)
def test_a_renamed_or_hollowed_required_check_is_rejected(tmp_path: Path, mutation: tuple[str, str]) -> None:
    anchor, replacement = mutation
    assert_rejects(check_the_required_check_is_pinned, workflow(tmp_path, mutate(anchor, replacement)))


def test_two_jobs_reporting_the_required_check_are_rejected(tmp_path: Path) -> None:
    second = mutate("jobs:\n", "jobs:\n  other:\n    name: Tests\n    runs-on: ubuntu-latest\n    steps:\n      - run: 'true'\n")
    assert_rejects(check_the_required_check_is_pinned, workflow(tmp_path, second))
    assert len(required_check_jobs([workflow(tmp_path, second, "two.yml")])) == 2


def test_a_missing_gate_workflow_is_a_failure_not_an_empty_parametrisation() -> None:
    """The pin runs over GATE_FILES, which is derived from the directory; if
    tests.yml vanished the parametrisation would be empty. `test_both_gate_
    workflows_exist` is the assertion that turns that into red, and this
    checks the derivation actually reports absence."""
    assert workflow_files_in(WORKFLOWS_DIR / "absent") == []
    assert [p.name for p in GATE_FILES] == sorted(GATE_WORKFLOWS)


def test_a_workflow_with_none_of_the_subjects_reports_them_missing(tmp_path: Path) -> None:
    hollow = 'name: Hollow\n"on": [push]\npermissions:\n  contents: read\njobs:\n  nothing:\n    runs-on: ubuntu-latest\n    steps:\n      - name: Do nothing\n        run: "true"\n'
    assert missing_subjects([workflow(tmp_path, hollow)]) == ["checkout", "gate", "pytest", "python-version", "required-check", "timeout-minutes", "upload"]
    assert missing_subjects([workflow(tmp_path, GOOD_WORKFLOW, "good.yml")]) == []


def test_the_disclosed_holes_are_real(tmp_path: Path) -> None:
    """What still gets through, asserted open.

    1. `( cmd ) || true`: the failure is in a subshell, errexit never sees
       it, the executed rule reports nothing; the textual net catches it.
    2. `bash -c 'cmd || true'`: the inner shell is a stub, so the inner text
       is never executed or read. Nothing here catches it.
    3. Indirection through a variable: reported as UNMODELLED, so the check
       fails for "could not model this" rather than "this swallows".
    4. `cd tests/unit && pytest` narrows by directory with a clean command
       line. `working-directory:` is caught on the required check's steps;
       the `cd` is not.
    5. `PYTEST_ADD""OPTS=-x` assembled from pieces defeats the token rule.
    6. The credential-on-a-command-line rule is textual and reads `$NAME`:
       `python x.py --key "$(printenv CBB_ODDS_API_KEY)"` names the variable
       with no `$` in front of it and passes. The rule catches the `$` shape
       wherever it sits, including an intermediate assignment.
    7. The ten operational workflows are held to the corpus rules only.
       Their `continue-on-error`, `|| true` and `if-no-files-found: warn` are
       deliberate and are not executed here — and warn is the family of the
       purchase defect this file pins by path. That is a scope, stated.
       `publish-board.yml` is the seventh and is inside that scope: its
       restore step carries `continue-on-error` because a board built before
       the first card is schedule-only on purpose, and its history upload
       carries `warn` because the first publish has no history to keep.

    Three more from attacking the 2026-09-04 rules, each measured:

    8. The whole-command pin is EXACT, and that cuts both ways. `python3` in
       place of `python`, or the gate's two arguments in the other order, is
       refused although either would run. A rule that pins a command pins the
       command; the cost is that a legitimate rewording is a red build until
       someone edits this file too.
    9. The junit path has to be spelled the SAME way in the suite line and
       the gate line. `${{ runner.temp }}/junit.xml` written and
       `$RUNNER_TEMP/junit.xml` gated is the same file and is refused, by
       `the_gate_reads_the_evidence_this_run_wrote`, which compares strings.
    10. `PYTHONSAFEPATH` is required on the step that runs pytest and on no
       other step and in no other workflow — and the exposure it leaves
       behind is NOT one shape but two. `python -m pytest` and
       `python -m compileall` put the WORKING DIRECTORY at `sys.path[0]`,
       which is the route a tracked root `pytest.py` takes.
       `python scripts/check_test_results.py` does not: run below, the
       interpreter puts the SCRIPT'S OWN directory at `sys.path[0]` and the
       working directory nowhere on the path. So the gate step's exposure is
       a tracked `scripts/<stdlib name>.py`, and the byte-compile step's is
       the root-level one; the ten operational workflows run both shapes.
       An earlier version of this item named the working directory for all of
       them, which is the wrong mechanism for the gate step. Both arms are run
       below, and so is the one that shows what the variable buys: under
       `PYTHONSAFEPATH=1` a module in the working directory is not importable
       at all and the script's own directory is off the path too. Neither
       exposure is closed on the steps that do not set it.
    11. Branch protection is measured out of band, and no rule in this file
       reads it. Measured 2026-09-05 with
       `gh api repos/cooperross399/cbb-betting-lab/branches/main/protection`,
       main requires the context `Tests` and no other — so a red
       `Ledger Guard`, a gate this file executes under stubs like the other,
       does not hold the merge button — and `required_status_checks.strict`
       is false, so a green tick may have been earned against a base main has
       since moved past. What IS assertable here is the half that makes the
       first sentence bite: the ledger gate reports under a context this file
       does not pin as required.
    """
    subshell = f"( {GATE_COMMAND} ) || true"
    assert swallow_findings(subshell + "\n") == []
    assert unguarded_or_branches(subshell) == ["true"]

    nested = f"bash -c '{GATE_COMMAND} || true'"
    assert swallow_findings(nested + "\n") == []
    assert unguarded_or_branches(nested) == []

    findings = swallow_findings('GATE="python gate.py || true"\neval "$GATE"\n')
    assert findings and "never modelled" in findings[0]

    check_the_suite_is_never_narrowed(workflow(tmp_path, mutate(SUITE_LINE, 'cd tests/unit && python -m pytest -q --junit-xml="$RUNNER_TEMP/j.xml"'), "moved.yml"))
    for assembled in ('export PYTEST_ADD""OPTS=-x', "export PYTEST_${X}ADDOPTS=-x"):
        assert not PYTEST_ADDOPTS_TOKEN.search(assembled)

    check_the_credential_is_never_spelled_onto_a_command_line(
        workflow(tmp_path, mutate(f"        run: {GATE_COMMAND}\n", '        run: python x.py --key "$(printenv CBB_ODDS_API_KEY)"\n'), "indirect.yml")
    )
    # 6 is honest only while the `$` shapes ARE rejected, the intermediate
    # assignment included.
    for direct in ('python x.py --key "$CBB_ODDS_API_KEY"', 'X=$CBB_ODDS_API_KEY\n          python x.py --key "$X"'):
        assert_rejects(
            check_the_credential_is_never_spelled_onto_a_command_line,
            workflow(tmp_path, mutate(f"        run: {GATE_COMMAND}\n", f"        run: |\n          {direct}\n"), "direct.yml"),
        )

    # 8 and 9 are honest only while those spellings ARE refused.
    for reworded in (
        "        run: python3 scripts/check_test_results.py",
        "        run: /usr/bin/env python scripts/check_test_results.py",
    ):
        assert_rejects(
            check_the_gate_line_is_pinned_as_a_whole_command,
            workflow(tmp_path, GOOD_WORKFLOW.replace("        run: python scripts/check_test_results.py", reworded)),
        )
    assert_rejects(
        check_the_gate_reads_the_evidence_this_run_wrote,
        workflow(tmp_path, mutate(SUITE_LINE, 'python -m pytest -q -rs --junit-xml="${{ runner.temp }}/junit.xml"')),
    )
    # 10: only the pytest step is required to carry it.
    safepath_steps = [
        step.get("name")
        for path in GATE_FILES
        for job in jobs_of(load(path)).values()
        for step in steps_of(job)
        if isinstance(step.get("env"), dict) and SAFE_PATH_VARIABLE in step["env"]
    ]
    assert safepath_steps == ["Run the suite"], safepath_steps

    # 10, the mechanism, RUN rather than recalled: `-m` and `script.py` do not
    # leave the same directory on sys.path, so they do not leave the same
    # hole. The environment is built explicitly, because the step that runs
    # this suite sets PYTHONSAFEPATH and would otherwise decide both arms.
    probe_root = tmp_path / "sys-path-probe"
    (probe_root / "scripts").mkdir(parents=True)
    probe = "import sys\nprint(sys.path[0])\n"
    (probe_root / "scripts" / "probe.py").write_text(probe, encoding="utf-8")
    (probe_root / "asmodule.py").write_text(probe, encoding="utf-8")

    def _probe(argv: list[str], *, safe_path: bool) -> subprocess.CompletedProcess:
        environment = dict(os.environ)
        environment.pop(SAFE_PATH_VARIABLE, None)
        if safe_path:
            environment[SAFE_PATH_VARIABLE] = "1"
        return subprocess.run(
            [sys.executable, *argv],
            cwd=probe_root, env=environment, capture_output=True, text=True, timeout=60,
        )

    by_script = _probe(["scripts/probe.py"], safe_path=False)
    by_module = _probe(["-m", "asmodule"], safe_path=False)
    assert by_script.returncode == 0, by_script.stderr
    assert by_module.returncode == 0, by_module.stderr
    assert by_script.stdout.strip() == str(probe_root / "scripts"), by_script.stdout
    assert Path(by_module.stdout.strip()).resolve() == probe_root.resolve(), by_module.stdout

    # And with the variable the suite step sets, NEITHER directory is there:
    # a module sitting in the working directory is not importable at all, and
    # the script's own directory is off the path too.
    assert _probe(["-m", "asmodule"], safe_path=True).returncode != 0
    guarded = _probe(["scripts/probe.py"], safe_path=True)
    assert guarded.returncode == 0, guarded.stderr
    assert guarded.stdout.strip() != str(probe_root / "scripts"), guarded.stdout

    # 11: the ledger gate reports under a context this file does not pin as
    # required, which is why protection requiring only `Tests` leaves it out.
    ledger_job_names = {
        job.get("name") for job in jobs_of(load(WORKFLOWS_DIR / LEDGER_WORKFLOW)).values()
    }
    assert REQUIRED_CHECK not in ledger_job_names, ledger_job_names

    operational = [p for p in WORKFLOW_FILES if p.name not in GATE_WORKFLOWS]
    assert len(operational) == 10, [p.name for p in operational]
    warning_uploads = [
        p.name for p in operational
        for step in steps_using(load(p), "actions/upload-artifact")
        if (step.get("with") or {}).get("if-no-files-found") != "error"
    ]
    assert warning_uploads, "every operational upload now errors on nothing to upload; move this out of the ledger and into the corpus rules"


def _step_names(path: Path) -> list[str]:
    """The `- name:` entries of a workflow, in order, comments excluded."""
    return [
        line.split("name:", 1)[1].strip()
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip().startswith("- name:")
    ]


def test_the_purchase_uploads_raw_responses_before_anything_can_die() -> None:
    """Defect S. Run 33917619764 spent 1,199,926 credits, then the store
    rebuild was OOM-killed and every later step — the raw-response upload and
    both cache saves — was skipped. Nothing was persisted.

    The raw responses ARE the purchase; the store is derived from them for
    free. So the upload of the responses must come before the rebuild, and
    before anything else that can fail. Order is read from the file.
    """
    names = _step_names(WORKFLOWS_DIR / "historical-purchase.yml")
    buy = names.index("Buy")
    upload = next(i for i, n in enumerate(names) if n.startswith("Upload the raw bought responses"))
    rebuild = next(i for i, n in enumerate(names) if n.startswith("Build the store"))
    assert buy < upload < rebuild, (
        f"Step order is {names[buy:rebuild + 1]}. The raw-response upload must "
        "sit between Buy and the rebuild, so a rebuild that dies cannot take "
        "the purchase with it."
    )


def test_the_purchase_rebuild_covers_every_wave() -> None:
    """Defect U. A rebuild scoped to the run's own wave appended onto a stale
    restored store, and the store shrank from 2.9M rows to 2.3M while the raw
    cache held everything."""
    text = (WORKFLOWS_DIR / "historical-purchase.yml").read_text(encoding="utf-8")
    rebuild = text[text.index("Build the store from the cached responses"):]
    rebuild = rebuild[: rebuild.index("- name:", 10)]
    assert "--waves all" in rebuild, (
        "The rebuild step scopes itself to this run's wave, so the store it "
        "writes omits every other wave the cache holds."
    )


# --------------------------------------------------------------------------
# The ledger guard on a branch's first push.
# --------------------------------------------------------------------------

ZERO_SHA = "0" * 40


def _base_resolution_block() -> str:
    """The real `run:` text of the guard's base-resolution step, by name."""
    document = yaml.safe_load((WORKFLOWS_DIR / LEDGER_WORKFLOW).read_text(encoding="utf-8"))
    for job in document["jobs"].values():
        for step in steps_of(job):
            if step.get("name") == "Resolve the base commit, or stop":
                return step["run"]
    raise AssertionError("the ledger guard has no 'Resolve the base commit, or stop' step")


def _resolve_base(event: str, before: str, failing: set[str], sandbox: Path) -> tuple[int, str]:
    """Run the real step under stubs with the event's env, and read what it
    resolved. `GITHUB_OUTPUT` is pointed at a sandbox file because the step
    appends `sha=...` there and `set -u` would otherwise abort on it."""
    out = sandbox / "github_output"
    out.write_text("", encoding="utf-8")
    prefix = (
        f"EVENT_NAME={_quote(event)}; PR_BASE_SHA=''; PUSH_BEFORE_SHA={_quote(before)}; "
        f"GITHUB_OUTPUT={_quote(str(out))}\n"
    )
    result = run_block_under_stubs(prefix + _base_resolution_block(), failing, sandbox)
    assert not result.unmodelled, f"commands reached the shell with no stub: {result.unmodelled}"
    return result.exit_code, out.read_text(encoding="utf-8")


def test_a_first_push_compares_against_main_instead_of_failing() -> None:
    """A branch's first push carries an all-zeros `before` — there is no
    previous tip. The guard used to exit 1 there, so every new branch opened
    with this check red and the PR run green, and a guard that is red on every
    first push is a guard people learn to ignore (seen on #6, #7 and #8).

    For a new branch the ledger's true base IS main: every commit on it is
    after main by definition. So the step fetches origin/main and compares
    against that, and the check runs rather than declining to."""
    with tempfile.TemporaryDirectory() as directory:
        code, output = _resolve_base("push", ZERO_SHA, set(), Path(directory))
    assert code == 0, "the guard still refuses to run on a first push"
    assert "sha=origin/main" in output, f"expected origin/main as the base, got {output!r}"


def test_a_later_push_still_compares_against_its_own_previous_tip() -> None:
    """The fallback is for the zero SHA only. A real `before` is the right
    base for a subsequent push and must not be replaced by main."""
    with tempfile.TemporaryDirectory() as directory:
        code, output = _resolve_base("push", "a" * 40, set(), Path(directory))
    assert code == 0
    assert "sha=" + "a" * 40 in output
    assert "origin/main" not in output


def test_a_first_push_that_cannot_fetch_main_fails_loudly() -> None:
    """If origin/main cannot be fetched there is no base, and the step must
    say the check did not run rather than pass by default."""
    with tempfile.TemporaryDirectory() as directory:
        code, output = _resolve_base("push", ZERO_SHA, {"git"}, Path(directory))
    assert code != 0, "a first push with no reachable main resolved a base from nothing"
    assert "sha=" not in output


def _response_cache_steps() -> tuple[list[dict], list[dict]]:
    """The purchase's response-cache steps, split into restores and saves.

    Read by name of the action rather than by step name, because the thing
    being checked is which half of `actions/cache` the workflow uses.
    """
    document = yaml.safe_load((WORKFLOWS_DIR / "historical-purchase.yml").read_text(encoding="utf-8"))
    steps = [
        step for job in document["jobs"].values() for step in steps_of(job)
        if str(step.get("uses", "")).startswith("actions/cache")
        and "historical_purchase" in str((step.get("with") or {}).get("path", ""))
    ]
    saves = [s for s in steps if str(s["uses"]).startswith("actions/cache/save@")]
    return [s for s in steps if s not in saves], saves


def test_the_purchase_restores_the_latest_cache_of_any_wave() -> None:
    """The cache restore must not be scoped to this run's wave.

    A wave-scoped first restore key HIT for a wave bought before and shadowed
    the any-wave fallback, so a rebuild dispatched as `core_team` restored only
    core_team's responses and rebuilt "all waves" from a disk that held one —
    2,946,929 rows reported while the props cache held the complete surviving
    set. The rebuild's `--waves all` was defeated one layer up.

    So: the key is unique per run (always a miss, so the post-step always
    saves), and the ONLY restore key is the any-wave prefix, which resolves to
    the most recently created cache — the last run of any wave, which already
    accumulated everything before it.
    """
    restores, _ = _response_cache_steps()
    assert len(restores) == 1, f"expected one response-cache restore step, found {len(restores)}"
    with_ = restores[0]["with"]
    assert "github.run_id" in with_["key"], "the save key must be unique per run so every run saves"
    assert "inputs.waves" not in with_["key"], "the key must not be wave-scoped"
    restore_keys = [k.strip() for k in str(with_.get("restore-keys", "")).splitlines() if k.strip()]
    assert restore_keys, "no restore-keys: a run would start from an empty cache every time"
    assert all("inputs.waves" not in k for k in restore_keys), (
        f"a wave-scoped restore key {restore_keys!r} hits before the any-wave one "
        "and shadows it — the exact defect this test pins"
    )


def test_the_bought_responses_reach_the_resume_cache_on_a_red_job() -> None:
    """THE `if: always()` CLAIM, MADE CHECKABLE.

    `actions/cache`'s save is not a step: it is a post-step the runner
    registers, and the runner skips it when the job's conclusion is not
    success. `if: always()` on the combined action does not change that — `if:`
    governs the main (restore) step only. So for as long as the response cache
    was one `actions/cache@v4` step, every red run dropped its bought responses
    out of the `cbb-bought-<window>-` chain: the next dispatch resolved the
    prefix to the last SUCCESSFUL run's cache and re-bought everything the
    stopped run had paid for, at ten times the live rate.

    Two runs made that concrete. Defect S's OOM (33917619764, 1,199,926
    credits) and, now that `buy_historical_prices.py` returns 7 on a quota
    stop, every quota-stopped purchase — the exit code was added precisely so
    those runs are red.

    The shape that actually persists is `actions/cache/restore` plus an
    explicit `actions/cache/save` with `if: always()`, which is a real step and
    runs on a failed job. Pinned here on four points: the split exists, the
    save carries `if: always()`, it writes the same path the restore read under
    the restore's own (per-run, always-missing) key, and it sits before the
    rebuild that was OOM-killed.
    """
    restores, saves = _response_cache_steps()
    assert len(restores) == 1 and len(saves) == 1, (
        f"the response cache is {len(restores)} restore step(s) and {len(saves)} "
        "save step(s). A single combined `actions/cache` step saves at a "
        "post-step gated on job success, so a red run persists nothing it bought."
    )
    restore, save = restores[0], saves[0]
    assert str(restore["uses"]).startswith("actions/cache/restore@"), (
        f"the restore step uses {restore['uses']!r}; the combined action's save "
        "is a post-step the runner skips on a red job"
    )
    # NOT asserted here: that `save["uses"]` starts with `actions/cache/save@`.
    # `_response_cache_steps` selects `saves` with exactly that predicate, so
    # the assertion could never fail — any mutation that would break it empties
    # `saves` and is caught by the `len(saves) == 1` above instead.
    condition = str(save.get("if", "")).strip()
    assert condition.startswith("always()"), (
        f"the response-cache save carries `if: {save.get('if')!r}`. Without "
        "`always()` a quota stop (exit 7) or an OOM-killed rebuild loses every "
        "response the run paid for."
    )
    assert save["with"]["path"] == restore["with"]["path"], (
        f"the save writes {save['with']['path']!r} and the restore read "
        f"{restore['with']['path']!r}; a save of the wrong directory is defect L again"
    )
    assert save["with"]["key"] == restore["with"]["key"], (
        "the save key differs from the restore key, so the cache the next "
        "dispatch's prefix resolves to is not the one this run wrote"
    )
    assert "github.run_attempt" in str(save["with"]["key"]), (
        f"the response-cache key is {save['with']['key']!r}, which is stable "
        "across attempts of the same run. Once the save runs on red jobs, the "
        "FIRST failed attempt reserves the key for ever, so `Re-run failed "
        "jobs` — the recovery the exit-7 banner tells the operator to perform "
        "— buys responses it can never write to the resume chain."
    )
    # Position read from the step list itself, by what each step DOES, so a
    # renamed step is still found and a moved one is still caught.
    document = yaml.safe_load((WORKFLOWS_DIR / "historical-purchase.yml").read_text(encoding="utf-8"))
    steps = [s for job in document["jobs"].values() for s in steps_of(job)]
    buy = next(i for i, s in enumerate(steps) if "buy_historical_prices.py $FLAGS" in str(s.get("run", "")))
    saved = next(i for i, s in enumerate(steps) if str(s.get("uses", "")).startswith("actions/cache/save@"))
    rebuild = next(i for i, s in enumerate(steps) if "--rebuild" in str(s.get("run", "")))
    assert buy < saved < rebuild, (
        "step order is "
        f"{[s.get('name') or s.get('uses') for s in steps[min(buy, saved):max(rebuild, saved) + 1]]}. "
        "The response-cache save must sit between Buy and the rebuild: defect "
        "S's rebuild was OOM-killed and took every later step with it."
    )

    # THE DIRECTORY IS NO LONGER CREATED FOR THE SAVE'S BENEFIT. It was, once:
    # `actions/cache/save` fails on a missing path and the default dispatch of
    # this workflow is dry, so an unconditional `mkdir -p` kept a dry run from
    # going red at its own persistence step. But that mkdir guaranteed there
    # was always an empty directory to write, which is how an `always()` save
    # could overwrite the head of the resume chain with nothing. The count gate
    # replaces it and subsumes its reason: a dry run counts zero and skips the
    # save, so there is no missing path to fail on.
    # See `test_an_empty_response_directory_is_never_saved_over_the_resume_chain`.


def test_the_purchase_can_merge_an_orphaned_lineage_from_its_artifact() -> None:
    """The any-wave restore key resolves to ONE cache — the latest — so a run
    whose cache was saved before another run started is a lineage the chain
    never restores again. The 609-event ladders run survived only in its own
    cache and its artifact while every later run restored the props lineage.

    The workflow must be able to merge a named run's raw-response artifact on
    top of the restored cache before the rebuild, so the post-save holds the
    union and every later run inherits it."""
    document = yaml.safe_load((WORKFLOWS_DIR / "historical-purchase.yml").read_text(encoding="utf-8"))
    triggers = document.get("on") or document.get(True) or {}
    inputs = triggers["workflow_dispatch"]["inputs"]
    assert "merge_artifact_runs" in inputs
    names = [s.get("name", "") for job in document["jobs"].values() for s in steps_of(job)]
    merge = next(i for i, n in enumerate(names) if n.startswith("Merge prior runs"))
    restore = next(i for i, n in enumerate(names) if n == "Restore the bought responses")
    rebuild = next(i for i, n in enumerate(names) if n.startswith("Build the store"))
    assert restore < merge < rebuild, f"merge must sit between restore and rebuild; order is {names[restore:rebuild+1]}"
    step = [s for job in document["jobs"].values() for s in steps_of(job) if str(s.get("name","")).startswith("Merge prior runs")][0]
    assert "cp -Rn" in step["run"], "an existing response must never be overwritten by an older lineage's copy"
# --------------------------------------------------------------------------
# The four rules added on 2026-09-04, each watched failing.
# --------------------------------------------------------------------------


@pytest.mark.parametrize(
    "argument",
    ["--version", "-h", "--help", "-vv", "--tb=short", "--durations=10", "--failed-first", "-p", "--co", "-x"],
)
def test_an_argument_that_is_not_on_the_whitelist_is_rejected(tmp_path: Path, argument: str) -> None:
    """`--version`, `-h` and `--help` are the three that matter: each exits 0,
    runs no test and writes NO junit. The rest are on the list because a
    whitelist refuses everything nobody wrote down, which is the point of
    having one."""
    text = mutate(SUITE_LINE, f'python -m pytest -q -rs {argument} --junit-xml="$RUNNER_TEMP/junit.xml"')
    assert_rejects(check_the_suite_line_carries_only_whitelisted_arguments, workflow(tmp_path, text))


@pytest.mark.parametrize("flag", ["-q", "-rs"])
def test_the_whitelisted_arguments_are_accepted(tmp_path: Path, flag: str) -> None:
    text = mutate(SUITE_LINE, f'python -m pytest {flag} --junit-xml="$RUNNER_TEMP/junit.xml"')
    check_the_suite_line_carries_only_whitelisted_arguments(workflow(tmp_path, text))


@pytest.mark.parametrize(
    "suite_line",
    [
        'python -m pytest -q -rs --junit-xml="tests/fixtures/green.xml"',
        'python -m pytest -q -rs --junit-xml="junit.xml"',
        'python -m pytest -q -rs --junit-xml="$RUNNER_TEMP/../tests/fixtures/green.xml"',
        'python -m pytest -q -rs --junit-xml "$RUNNER_TEMP/junit.xml"',
        'python -m pytest -q -rs --junit-xml="$RUNNER_TEMP/a.xml" --junit-xml="$RUNNER_TEMP/b.xml"',
        "python -m pytest -q -rs",
    ],
    ids=["tracked-fixture", "in-the-checkout", "escapes-the-temp", "separated-form", "two-junits", "no-junit"],
)
def test_a_junit_this_run_did_not_write_is_rejected(tmp_path: Path, suite_line: str) -> None:
    """The other half of the `--version` attack: the flag has to point
    somewhere only this run can have written."""
    assert_rejects(
        check_the_suite_line_carries_only_whitelisted_arguments,
        workflow(tmp_path, mutate(SUITE_LINE, suite_line)),
    )


def test_the_tracked_fixture_the_rule_refuses_is_really_tracked() -> None:
    """The rule's teeth rest on `git ls-files`, so the set has to be real."""
    tracked = tracked_paths()
    assert tracked, "git ls-files reported nothing; the tracked-path rule would pass on anything"
    assert "tests/test_workflows.py" in tracked
    assert "$RUNNER_TEMP/junit.xml" not in tracked


@pytest.mark.parametrize(
    "gate_line",
    [
        ': python scripts/check_test_results.py "$RUNNER_TEMP/junit.xml" --newer-than "$RUNNER_TEMP/suite_started_at"',
        'echo python scripts/check_test_results.py "$RUNNER_TEMP/junit.xml" --newer-than "$RUNNER_TEMP/suite_started_at"',
        'true python scripts/check_test_results.py "$RUNNER_TEMP/junit.xml" --newer-than "$RUNNER_TEMP/suite_started_at"',
        'python scripts/check_test_results.py "$RUNNER_TEMP/junit.xml"',
        'python scripts/check_test_results.py "$RUNNER_TEMP/junit.xml" --newer-than "tests/fixtures/marker"',
    ],
    ids=["no-op-colon", "echoed", "true-prefix", "no-marker", "marker-in-the-checkout"],
)
def test_a_gate_line_that_only_contains_the_gate_is_rejected(tmp_path: Path, gate_line: str) -> None:
    """Measured 2026-09-04: `: python scripts/check_test_results.py <path>`
    passed all fourteen gate rules as they then stood, because every one of
    them asked whether the line CONTAINED the script and the path."""
    text = mutate(f"        run: {GATE_COMMAND}\n", "        run: |\n          " + gate_line + "\n")
    assert_rejects(check_the_gate_line_is_pinned_as_a_whole_command, workflow(tmp_path, text))


def test_a_gate_step_that_does_more_than_gate_is_rejected(tmp_path: Path) -> None:
    """A second command in the gate step is a place to put the replacement."""
    text = gate_block('cp fixtures/green.xml "$RUNNER_TEMP/junit.xml"', GATE_COMMAND)
    assert_rejects(check_the_gate_line_is_pinned_as_a_whole_command, workflow(tmp_path, text))


@pytest.mark.parametrize(
    "gate_line",
    [
        ': python scripts/check_test_results.py "$RUNNER_TEMP/junit.xml" --newer-than "$RUNNER_TEMP/suite_started_at"',
        'echo python scripts/check_test_results.py "$RUNNER_TEMP/junit.xml" --newer-than "$RUNNER_TEMP/suite_started_at"',
    ],
    ids=["no-op-colon", "echoed"],
)
def test_a_gate_step_that_never_invokes_the_gate_is_rejected(tmp_path: Path, gate_line: str) -> None:
    """The EXECUTED half. Under `:` the word `python` is an argument to a
    builtin: no stub is entered, so the invocation list is empty and the rule
    reports that nothing ran, rather than that a spelling was wrong."""
    text = mutate(f"        run: {GATE_COMMAND}\n", "        run: |\n          " + gate_line + "\n")
    assert_rejects(check_the_gate_step_really_runs_the_gate, workflow(tmp_path, text))


def test_the_executed_gate_rule_sees_the_real_gate_run(tmp_path: Path) -> None:
    """The control: the pinned command IS observed being invoked, with the
    script as its first argument."""
    check_the_gate_step_really_runs_the_gate(workflow(tmp_path, GOOD_WORKFLOW))
    with tempfile.TemporaryDirectory() as directory:
        result = run_block_under_stubs(GATE_COMMAND + "\n", set(), Path(directory), record_invocations=True)
    assert [(w, a[0]) for w, a in result.invocations] == [("python", f"scripts/{GATE_SCRIPT}")]


@pytest.mark.parametrize("value", ["", "'0'", "0", "'true'"], ids=["absent", "zero-string", "zero", "true"])
def test_a_suite_step_without_pythonsafepath_is_rejected(tmp_path: Path, value: str) -> None:
    if value:
        text = mutate(SAFEPATH_BLOCK, f"        env:\n          PYTHONSAFEPATH: {value}\n")
    else:
        text = mutate(SAFEPATH_BLOCK, "")
    assert_rejects(check_the_suite_step_disables_the_path_shadows, workflow(tmp_path, text))


@pytest.mark.parametrize(
    "mutation",
    [
        ("    runs-on: ubuntu-latest\n", "    runs-on: ubuntu-latest\n    needs: prep\n"),
        ("jobs:\n", "jobs:\n  prep:\n    runs-on: ubuntu-latest\n    if: false\n    steps:\n      - run: 'true'\n"),
        ("jobs:\n", "jobs:\n  prep:\n    runs-on: ubuntu-latest\n    if: ${{ github.event_name == 'schedule' }}\n    steps:\n      - run: 'true'\n"),
    ],
    ids=["needs-on-the-required-job", "a-second-job-with-if-false", "a-second-job-with-any-if"],
)
def test_a_needs_or_a_conditional_neighbour_is_rejected(tmp_path: Path, mutation: tuple[str, str]) -> None:
    """`needs:` is `if: false` reworded, and it is one line.

    GitHub's troubleshooting documentation states that a required check
    skipped by a CONDITION reports as Success — unlike one skipped by a path
    filter, which stays pending. So a required job that waits on a job which
    can be skipped is a required job that can be skipped into a green tick,
    and this file could not see it: measured 2026-09-04, `needs: prep` with a
    `prep` carrying `if: false` passed every one of the twenty-four rules.
    """
    anchor, replacement = mutation
    assert_rejects(check_the_required_check_is_pinned, workflow(tmp_path, mutate(anchor, replacement)))


def test_a_secret_in_the_required_workflows_env_is_rejected(tmp_path: Path) -> None:
    """The bypass this rule was written for, in the spelling that worked.

    Binding the secrets context to an `env:` key on the suite step satisfies
    the corpus rule, which permits exactly that, and it passed the whole module
    before this rule existed. The required workflow gets no credential at all,
    so here it must be refused.
    """
    anchor = "      - name: Run the suite\n        env:\n"
    for spelling in (
        "          TOK: ${{ secrets.CBB_ODDS_API_KEY }}\n",
        "          TOK: ${{ secrets['CBB_ODDS_API_KEY'] }}\n",
        "          TOK: ${{ toJSON(secrets) }}\n",
        "          TOK: ${{ SECRETS.CBB_ODDS_API_KEY }}\n",
    ):
        assert_rejects(
            check_the_required_workflow_holds_no_secret_at_all,
            workflow(tmp_path, mutate(anchor, anchor + spelling)),
        )


def test_the_secret_name_in_prose_is_not_a_secret_reference(tmp_path: Path) -> None:
    """The header names the secret in prose deliberately, so the rule must not
    reject the real file. A rule that rejects correct work is a rule somebody
    deletes."""
    check_the_required_workflow_holds_no_secret_at_all(WORKFLOWS_DIR / TESTS_WORKFLOW)


# --------------------------------------------------------------------------
# The gameday card has the tables it prices from, because they are built first.
# --------------------------------------------------------------------------

GAMEDAY_WORKFLOW = "cbb-gameday-refresh.yml"


def _card_job_steps() -> list[dict]:
    path = WORKFLOWS_DIR / GAMEDAY_WORKFLOW
    assert path.is_file(), f"{GAMEDAY_WORKFLOW} is missing"
    document = load(path)
    jobs = jobs_of(document)
    assert "card" in jobs, f"{GAMEDAY_WORKFLOW} has no `card` job; found {sorted(jobs)}"
    steps = steps_of(jobs["card"])
    assert steps, "the card job has no steps"
    return steps


def _step_index_running(steps: list[dict], script: str) -> int:
    """The index of the ONE step whose run block executes `script`."""
    hits = [
        i for i, step in enumerate(steps)
        if isinstance(step.get("run"), str)
        and any(script in line for line in commands(step["run"]))
    ]
    assert len(hits) == 1, f"{script} is run by {len(hits)} step(s) of the card job; expected exactly one"
    return hits[0]


def test_the_gameday_card_runs_after_the_tables_it_prices_from_are_built() -> None:
    """`run_gameday_card.py` now refuses without `cbb_team_games.csv`, so the
    step that builds it must come first in the same job — parsed from the YAML
    and located by the command it runs, not by a step name. A card step ahead
    of the build step would refuse every slot of the season."""
    steps = _card_job_steps()
    build = _step_index_running(steps, "scripts/build_datasets.py")
    card = _step_index_running(steps, "scripts/run_gameday_card.py")
    fetch = _step_index_running(steps, "scripts/fetch_cbb_data.py")

    assert fetch <= build < card, (
        f"fetch at step {fetch}, build at {build}, card at {card}: the tables are "
        "not on disk when the card runs"
    )
    # Within the one block, the fetch precedes the build.
    block = commands(steps[build]["run"])
    fetched = next(i for i, line in enumerate(block) if "fetch_cbb_data.py" in line)
    built = next(i for i, line in enumerate(block) if "build_datasets.py" in line)
    assert fetched < built, "the tables are built before the feeds they are built from are fetched"


def test_the_gameday_tables_step_builds_the_season_the_card_prices() -> None:
    """The build names the current season by hoopR's ending-year label, so the
    schedule the card joins on (`mbb_schedule_2027.parquet` for 2026-27) is
    fetched. A season list that stopped at 2026 would leave every 2026-27
    event with no fixture and the model with nothing to price."""
    steps = _card_job_steps()
    block = "\n".join(commands(steps[_step_index_running(steps, "scripts/build_datasets.py")]["run"]))
    assert re.search(r"SEASONS=\"[^\"]*\b2027\b", block), block


def test_the_gameday_card_step_reads_the_directory_the_build_step_writes() -> None:
    """The card step passes no `--processed-dir`, so it reads the default,
    `data/processed` — which is where `build_datasets.py` writes and where the
    ledger-restore step already `mkdir -p`s. Pinned so a future `--processed-dir`
    on one side and not the other is a red build rather than a refused season."""
    from cbb_betting_lab.config import PROCESSED_DIR, REPO_ROOT

    steps = _card_job_steps()
    card_block = "\n".join(commands(steps[_step_index_running(steps, "scripts/run_gameday_card.py")]["run"]))
    build_block = "\n".join(commands(steps[_step_index_running(steps, "scripts/build_datasets.py")]["run"]))
    default = str(Path(PROCESSED_DIR).relative_to(REPO_ROOT))
    assert default == "data/processed"
    if "--processed-dir" in card_block:
        assert re.search(r"--processed-dir\s+\"?data/processed", card_block), card_block
    assert "--output-dir" not in build_block or "data/processed" in build_block


# --------------------------------------------------------------------------
# The policy gate, executed rather than read.
#
# `docs/what_we_can_and_cannot_claim.md`, `data/manual/README.md` and
# `src/cbb_betting_lab/reports/what_we_can_claim.py` all say a market joins the
# allowlist "in a pull request whose policy gate is green". Until
# `.github/workflows/policy-gate.yml` existed there was no such gate: nothing
# under `.github/workflows/` opened a receipt, and a pull request carrying an
# unreceipted allowlist was green.
#
# The rules below are the gate's pin. The first three read the parsed file —
# its triggers, its permissions, and which command its step actually enters.
# The rest EXECUTE the gate's own run block, verbatim out of the YAML, against
# fabricated checkouts on disk: an unreceipted allowlist, a receipt whose
# evidence has moved underneath it, a receipt signed by Claude, and an
# allowlist entry the diff adds. A string assertion about a workflow's shell
# logic proves a spelling is present; these read the exit code.
# --------------------------------------------------------------------------

POLICY_GATE_PATH = WORKFLOWS_DIR / POLICY_GATE_WORKFLOW
#: The paths the gate reads, written as literals rather than imported from
#: `staging_provider_policy`. The module is what the gate calls; a test that
#: asked the module where the receipts live could not notice the two of them
#: agreeing on the wrong directory.
POLICY_FILE_RELATIVE = "data/manual/staging_provider_policy.json"
RECEIPTS_RELATIVE = "data/manual/human_acceptance_receipts"
#: Signers this repository could produce by itself, in the spellings
#: `staging_provider_policy.FORBIDDEN_SIGNER` is matched against.
SELF_SIGNATURES = ("Claude", "claude-code", "Claude Opus 5", "C.L.A.U.D.E.")


def policy_gate_step() -> dict:
    """The one step in the policy gate that runs the receipt checker."""
    steps = steps_running(load(POLICY_GATE_PATH), re.escape(RECEIPT_CHECKER))
    assert len(steps) == 1, (
        f"{POLICY_GATE_WORKFLOW} runs {RECEIPT_CHECKER} in {len(steps)} steps; the "
        "rules below execute one block and would silently stop covering the others"
    )
    return steps[0]


def policy_checkout(root: Path) -> Path:
    """A checkout-shaped directory: the data tree the gate reads, plus the
    real `src/` and `scripts/` so the block runs the tracked script."""
    tree = root / "checkout"
    (tree / RECEIPTS_RELATIVE).mkdir(parents=True)
    (tree / "data" / "outputs").mkdir(parents=True)
    (tree / "src").symlink_to(PROJECT_ROOT / "src")
    (tree / "scripts").symlink_to(PROJECT_ROOT / "scripts")
    return tree


def write_policy(tree: Path, *markets: str, mode: str = "reviewed") -> None:
    (tree / POLICY_FILE_RELATIVE).write_text(
        json.dumps(
            {
                "provider": "the_odds_api",
                "mode": mode,
                "allowlist": [
                    {
                        "market": market,
                        "receipt_id": f"r-{market}",
                        "approved_on": "2026-12-01",
                        "roi_floor": -0.02,
                        "evidence_checksum": "",
                        "minimum_bets": 200,
                        "note": "synthetic, in a temporary directory, for a test",
                    }
                    for market in markets
                ],
                "withdrawn": [],
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )


def write_receipt(
    tree: Path,
    market: str,
    *,
    signed_by: str = "Cooper Ross",
    evidence: bytes = b'{"roi": -0.031, "bets": 4830}\n',
    cite_instead: bytes | None = None,
    delete_evidence: bool = False,
) -> Path:
    """A receipt for `market` in `tree`, signed by `signed_by`.

    `cite_instead` cites the sha256 of OTHER bytes than the ones on disk,
    which is the evidence record that moved underneath a signature.
    `delete_evidence` writes the receipt and removes the record it cites.
    """
    relative = f"data/outputs/{market}_evidence.json"
    record = tree / relative
    record.write_bytes(evidence)
    digest = hashlib.sha256(cite_instead if cite_instead is not None else evidence).hexdigest()
    if delete_evidence:
        record.unlink()
    path = tree / RECEIPTS_RELATIVE / f"r-{market}.json"
    path.write_text(
        json.dumps(
            {
                "receipt_id": f"r-{market}",
                "market": market,
                "evidence": {"path": relative, "sha256": digest},
                "signed_by": signed_by,
                "signed_on": "2026-12-01",
                "note": "synthetic, in a temporary directory, for a test",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    return path


def run_policy_gate_for_real(
    tree: Path,
    *,
    event: str = "push",
    base_sha: str = "",
    blocks: tuple[str, ...] | None = None,
    extra_env: dict[str, str] | None = None,
) -> tuple[subprocess.CompletedProcess[str], str]:
    """The gate's run block, verbatim, executed against `tree` with a real
    interpreter and real git. Returns the completed process and the job
    summary the step wrote.

    `blocks` runs a whole SEQUENCE of `run:` blocks in order against one
    shared summary file, which is what a GitHub job does: the summary is a
    per-step file and the job's is every step's concatenated. It defaults to
    the gate's own single block, and the only caller that passes anything
    else is the one demonstrating what a second writer in the job does. The
    sequence stops at the first block that fails, and the process returned is
    the last one that ran.

    `extra_env` is applied AFTER the runner-file variables, which is the
    MODEL OF THE RUNNER this harness assumes, not a measurement of one: that
    GitHub composes the step's environment from the workflow's, then the
    job's, then the step's, and that the runner's own `GITHUB_STEP_SUMMARY`
    is overridable by all three. Nothing here has been checked against a real
    Actions run — no test in this file can reach one — so what the harness
    demonstrates is what the checker does when the variable IS overridden,
    and the claim that an `env:` at either level is what overrides it is read
    off GitHub's documented precedence rather than observed. If that
    precedence were ever wrong the rule would still be the safe one: it
    refuses the `env:` either way. It is how
    `test_a_job_or_workflow_level_env_redirecting_the_job_summary_is_rejected`
    measures what the redirect actually does before the rule refuses it. The
    summary returned is always the file the RUNNER made — the one a reviewer
    opens — and never the decoy.
    """
    assert HARNESS_SHELL, "no bash on PATH: the executed rules cannot run"
    binaries = tree.parent / "bin"
    binaries.mkdir(exist_ok=True)
    shim = binaries / "python"
    shim.write_text(f'#!/bin/sh\nexec {shlex.quote(sys.executable)} "$@"\n', encoding="utf-8")
    shim.chmod(0o755)
    environment = {
        "PATH": f"{binaries}:{os.environ.get('PATH', '/usr/bin:/bin')}",
        "HOME": str(tree),
        "LC_ALL": "C",
        "EVENT_NAME": event,
        "PR_BASE_SHA": base_sha,
    }
    for name in RUNNER_FILE_VARIABLES:
        target = tree.parent / name.lower()
        target.write_text("", encoding="utf-8")
        environment[name] = str(target)
    environment.update(extra_env or {})
    completed = None
    for index, block in enumerate(blocks if blocks is not None else (policy_gate_step()["run"],)):
        script = tree / f"run_block_{index}.sh"
        script.write_text(block, encoding="utf-8")
        completed = subprocess.run(
            [HARNESS_SHELL, "-e", str(script)],
            cwd=tree, env=environment, capture_output=True, text=True, timeout=120,
        )
        if completed.returncode != 0:
            break
    assert completed is not None, "no run block was executed"
    summary = (tree.parent / "github_step_summary").read_text(encoding="utf-8")
    return completed, summary


def commit_policy_tree(tree: Path) -> str:
    """`git init` plus one commit of the data tree. Returns the commit sha,
    which is what a pull request's base commit is."""
    identity = [
        "-c", "user.name=cbb tests", "-c", "user.email=tests@example.invalid",
        "-c", "commit.gpgsign=false",
    ]
    environment = dict(os.environ, HOME=str(tree.parent), GIT_CONFIG_NOSYSTEM="1", **GIT_IDENTITY)
    subprocess.run(["git", "init", "-q", "-b", "main", str(tree)], check=True, env=environment)
    subprocess.run(["git", "-C", str(tree), "add", "data"], check=True, env=environment)
    subprocess.run(
        ["git", "-C", str(tree), *identity, "commit", "-q", "-m", "base"],
        check=True, env=environment,
    )
    resolved = subprocess.run(
        ["git", "-C", str(tree), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True, env=environment,
    )
    return resolved.stdout.strip()


def test_the_policy_gate_fires_on_every_pull_request_and_filters_none_of_them() -> None:
    """The trigger, pinned. `pull_request` with no `paths:`, no `branches:`
    and no `types:`.

    The cluster this file closes asked for a gate "on every pull request
    touching data/manual/staging_provider_policy.json", and the natural
    spelling of that is a `paths:` filter. `check_no_trigger_is_path_filtered`
    refuses one, for a reason that applies here exactly: a path-filtered check
    is not reported on the pull requests it filters out, and the change that
    defeats a guard rarely touches the guard's own file. So the gate runs on
    every pull request instead, which is strictly more.
    """
    document = load(POLICY_GATE_PATH)
    pull_request = trigger_config(document, "pull_request")
    assert pull_request is not False, (
        f"{POLICY_GATE_WORKFLOW} does not fire on pull_request, so no pull request "
        "is ever checked and the sentence in the three documents is true of nothing"
    )
    if isinstance(pull_request, dict):
        for key in ("branches", "branches-ignore", "paths", "paths-ignore", "types"):
            assert key not in pull_request, (
                f"{POLICY_GATE_WORKFLOW}: pull_request carries `{key}:`; a filtered "
                "policy gate does not report on the pull requests it filters out"
            )
    for event in ("push", "workflow_dispatch"):
        assert trigger_config(document, event) is not False, (
            f"{POLICY_GATE_WORKFLOW} does not fire on {event}"
        )
    names = {job.get("name") for job in jobs_of(document).values()}
    assert REQUIRED_CHECK not in names, (
        f"{POLICY_GATE_WORKFLOW} reports under the required context {REQUIRED_CHECK!r}; "
        "two jobs under one context makes the context ambiguous"
    )


#: Anchors in the REAL policy gate, mutated on disk copies below. Spelled
#: here rather than in a fabricated control workflow so that a rewrite of the
#: gate which moves them fails loudly instead of mutating nothing.
POLICY_GATE_JOB_ANCHOR = "    runs-on: ubuntu-latest\n    timeout-minutes: 10\n"
POLICY_GATE_STEP_ANCHOR = (
    "      - name: Verify every allowlisted market against a receipt a person signed\n"
)
POLICY_GATE_JOBS_ANCHOR = "jobs:\n"
#: A neighbour job that never runs. Harmless on its own until a `needs:`
#: points at it, which is the next line down.
SKIPPED_NEIGHBOUR = (
    "  prep:\n    runs-on: ubuntu-latest\n    if: false\n    steps:\n      - run: 'true'\n"
)

POLICY_GATE_DEFEATS: dict[str, tuple[tuple[str, str], ...]] = {
    "if-false-on-the-job": ((POLICY_GATE_JOB_ANCHOR, POLICY_GATE_JOB_ANCHOR + "    if: false\n"),),
    "if-false-on-the-verifying-step": (
        (POLICY_GATE_STEP_ANCHOR, POLICY_GATE_STEP_ANCHOR + "        if: ${{ false }}\n"),
    ),
    "dispatch-only-on-the-job": (
        (
            POLICY_GATE_JOB_ANCHOR,
            POLICY_GATE_JOB_ANCHOR + "    if: github.event_name == 'workflow_dispatch'\n",
        ),
    ),
    "needs-on-the-job": ((POLICY_GATE_JOB_ANCHOR, POLICY_GATE_JOB_ANCHOR + "    needs: prep\n"),),
    "a-skipped-neighbour": (
        (POLICY_GATE_JOBS_ANCHOR, POLICY_GATE_JOBS_ANCHOR + SKIPPED_NEIGHBOUR),
    ),
    "needs-a-skipped-neighbour": (
        (POLICY_GATE_JOBS_ANCHOR, POLICY_GATE_JOBS_ANCHOR + SKIPPED_NEIGHBOUR),
        (POLICY_GATE_JOB_ANCHOR, POLICY_GATE_JOB_ANCHOR + "    needs: prep\n"),
    ),
    "a-matrix-that-renames-the-context": (
        (
            POLICY_GATE_JOB_ANCHOR,
            POLICY_GATE_JOB_ANCHOR + "    strategy:\n      matrix:\n        python: ['3.12']\n",
        ),
    ),
    "always-on-the-verifying-step": (
        (POLICY_GATE_STEP_ANCHOR, POLICY_GATE_STEP_ANCHOR + "        if: always()\n"),
    ),
    "continue-on-error-on-the-job": (
        (POLICY_GATE_JOB_ANCHOR, POLICY_GATE_JOB_ANCHOR + "    continue-on-error: true\n"),
    ),
}


def policy_gate_mutated(tmp_path: Path, edits: tuple[tuple[str, str], ...]) -> Path:
    """The real gate on disk, with `edits` applied, written where the rule
    will read it under its own name."""
    text = POLICY_GATE_PATH.read_text(encoding="utf-8")
    for anchor, replacement in edits:
        assert anchor in text, f"anchor no longer in {POLICY_GATE_WORKFLOW}: {anchor!r}"
        text = text.replace(anchor, replacement, 1)
    return workflow(tmp_path, text, POLICY_GATE_WORKFLOW)


@pytest.mark.parametrize("defeat", sorted(POLICY_GATE_DEFEATS), ids=sorted(POLICY_GATE_DEFEATS))
def test_a_condition_that_skips_the_policy_gate_is_rejected(tmp_path: Path, defeat: str) -> None:
    """One `if:` line, and the gate never runs while the suite stays green.

    GitHub reports a check skipped by a CONDITION as **Success**. That is the
    defect `check_the_required_check_is_pinned` exists for on `Tests`, and
    until this rule the policy gate had none of it: measured, each spelling
    below passed every other rule in this file. `needs:` is the same defeat
    with a different keyword — a job that waits on a job which can be skipped
    is a job that can be skipped — and a matrix is the same verdict reported
    under a name no promise in this repository makes.
    """
    assert_rejects(
        check_the_policy_gate_runs_unconditionally,
        policy_gate_mutated(tmp_path, POLICY_GATE_DEFEATS[defeat]),
    )


def test_the_policy_gate_as_written_carries_no_condition(tmp_path: Path) -> None:
    """The control for the rule above: the gate on disk, copied unedited,
    passes. Without this the rejections could all be coming from a mutation
    that broke the YAML rather than from the condition it added."""
    check_the_policy_gate_runs_unconditionally(policy_gate_mutated(tmp_path, ()))
    check_the_policy_gate_runs_unconditionally(POLICY_GATE_PATH)


#: A workflow that publishes a SECOND check under the gate's context and
#: verifies nothing. Everything about it is legal YAML and legal Actions; the
#: only thing wrong with it is the job's `name:`, which is the whole point.
IMPOSTOR_WORKFLOW = f"""name: Nightly Something

on:
  pull_request:
  push:

permissions:
  contents: read

jobs:
  something:
    name: {POLICY_GATE_CHECK}
    runs-on: ubuntu-latest
    timeout-minutes: 5
    steps:
      - name: Report
        run: 'true'
"""


def test_a_second_workflow_may_not_publish_a_check_under_the_gates_name(
    tmp_path: Path,
) -> None:
    """The hole the file-local uniqueness check could not see.

    `check_the_policy_gate_runs_unconditionally` asked "how many jobs in THIS
    FILE carry `name: Policy Gate`?", and a check context is a job name that
    nothing scopes to a file. So `.github/workflows/anything-else.yml` could
    carry a job named `Policy Gate` whose only step is `true`, publish a
    green tick under the context five documents in this repository promise,
    and every rule in this file — including the one that pins the gate's own
    job property by property — kept passing. The verdict a reviewer read
    would be whichever of the two checks they happened to look at.

    So the question is asked of a CORPUS: the real gate plus one impostor is
    refused, the real gate alone is accepted, and the accepted answer names
    the job it accepted rather than counting to one.
    """
    corpus = tmp_path / "workflows"
    corpus.mkdir()
    shutil.copyfile(POLICY_GATE_PATH, corpus / POLICY_GATE_WORKFLOW)
    alone = sorted(corpus.glob("*.yml"))
    assert sole_reporter_of(alone, POLICY_GATE_CHECK)[:2] == (
        POLICY_GATE_WORKFLOW,
        POLICY_GATE_JOB_ID,
    ), "the real gate copied on its own no longer reports the check"

    (corpus / "nightly-something.yml").write_text(IMPOSTOR_WORKFLOW, encoding="utf-8")
    both = sorted(corpus.glob("*.yml"))
    with pytest.raises(AssertionError):
        sole_reporter_of(both, POLICY_GATE_CHECK)

    # ...and the impostor is not rejected for being a bad workflow. On its own
    # it is the only reporter, which is exactly why nothing else caught it.
    assert sole_reporter_of([corpus / "nightly-something.yml"], POLICY_GATE_CHECK)[1] == (
        "something"
    )


#: The anchor inside the gate's own verify block, so a plant can be put
#: THERE — in a step that legitimately runs the checker — and not only in a
#: step beside it. Without this case the rule's "no step names
#: GITHUB_STEP_SUMMARY" assertion could never fail on its own: a brand new
#: step is already refused for not being the checker or a permitted action.
POLICY_GATE_BLOCK_ANCHOR = "          set -euo pipefail\n"


def planted_echo() -> str:
    """The shell line that appends the green verdict to a step's own summary."""
    return f"echo '{GREEN_VERDICT}' >> \"${STEP_SUMMARY_VARIABLE}\""


#: The two ways a second verdict reaches the job summary from inside this
#: job, with the number of `run:` blocks each leaves behind. Both are legal
#: YAML and legal Actions; `$GITHUB_STEP_SUMMARY` is a per-STEP file whose
#: contents GitHub concatenates, so no scrub inside
#: `scripts/check_allowlist_receipts.py` can reach either — the checker never
#: sees the text.
#: Each plant, and the number of `run:` blocks the mutated file is left with.
#: The edit itself is built when the test runs, because it is spelled out of
#: `GREEN_VERDICT`, which is defined with the rest of the verdict wording
#: further down this file.
SECOND_AUTHORS: dict[str, int] = {
    "a-sibling-step-before-the-checker": 2,
    "a-line-inside-the-checkers-own-block": 1,
}


def second_author_edit(plant: str) -> tuple[str, str]:
    """The one anchor/replacement pair that plants `plant` in the real gate."""
    if plant == "a-sibling-step-before-the-checker":
        return (
            POLICY_GATE_STEP_ANCHOR,
            "      - name: Warm up\n        run: |\n          "
            + planted_echo()
            + "\n"
            + POLICY_GATE_STEP_ANCHOR,
        )
    return (
        POLICY_GATE_BLOCK_ANCHOR,
        POLICY_GATE_BLOCK_ANCHOR + "          " + planted_echo() + "\n",
    )


@pytest.mark.parametrize("plant", sorted(SECOND_AUTHORS), ids=sorted(SECOND_AUTHORS))
def test_a_step_that_writes_the_job_summary_beside_the_checker_is_rejected(
    tmp_path: Path, plant: str
) -> None:
    """A second author of the summary, executed and then refused.

    The scrub in `scripts/check_allowlist_receipts.py` takes the verdict
    wording out of every line THAT SCRIPT prints. It cannot touch a line the
    script never sees, and `$GITHUB_STEP_SUMMARY` is a per-step file whose
    contents GitHub concatenates into the one summary a reviewer reads. So a
    step in the gate's own job that echoes the green sentence into its own
    copy puts a green verdict above the red one, in a run that failed — from
    a sibling step, or from a line inside the verify step's own block, which
    is the same defect wearing the step the rule expects to be there.

    This runs it. The mutated workflow's run blocks are executed in order
    against a tree with an unreceipted market and one shared summary file,
    and the green sentence IS in the summary of the failing run — the hole,
    measured rather than argued. Then the rule refuses the workflow that
    produced it, and the real gate, executed the same way, produces a red
    summary with no green sentence in it.
    """
    expected_blocks = SECOND_AUTHORS[plant]
    mutated = policy_gate_mutated(tmp_path, (second_author_edit(plant),))
    blocks = tuple(block for _, block in run_blocks(load(mutated)))
    assert len(blocks) == expected_blocks, (
        f"{plant} left {len(blocks)} run block(s), not {expected_blocks}: {blocks}"
    )

    root = tmp_path / plant
    root.mkdir()
    tree = policy_checkout(root)
    write_policy(tree, "spread")
    refused, summary = run_policy_gate_for_real(tree, blocks=blocks)
    assert refused.returncode != 0, f"the receipt check did not fail: {refused.stdout}"
    assert GREEN_VERDICT in summary, (
        "the planted green verdict is not in the summary, so this case no longer "
        f"demonstrates the hole the rule below closes:\n{summary}"
    )
    assert_rejects(check_only_the_receipt_checker_writes_the_gates_job_summary, mutated)

    clean_root = tmp_path / f"{plant}-control"
    clean_root.mkdir()
    clean = policy_checkout(clean_root)
    write_policy(clean, "spread")
    also_refused, clean_summary = run_policy_gate_for_real(clean)
    assert also_refused.returncode != 0, also_refused.stdout
    assert GREEN_VERDICT not in clean_summary, clean_summary
    check_only_the_receipt_checker_writes_the_gates_job_summary(POLICY_GATE_PATH)


def test_the_summary_variable_is_found_outside_a_run_block(tmp_path: Path) -> None:
    """`run:` is one of the places a step can name the variable.

    An `env:` on the checkout step redirects where a later `>>` writes just
    as well, and a rule that reads only `run:` is a rule about a spelling.
    `strings_within` walks the whole step, and this is the case that says so.
    """
    mutated = policy_gate_mutated(
        tmp_path,
        (
            (
                "      - name: Set up Python\n",
                "      - name: Set up Python\n"
                f"        env:\n          {STEP_SUMMARY_VARIABLE}: /tmp/elsewhere\n",
            ),
        ),
    )
    complained = rejection_message(
        check_only_the_receipt_checker_writes_the_gates_job_summary, mutated
    )
    assert "step 'Set up Python'" in complained, (
        "the rule refused it, but not from the STEP scan — the catch-all at the "
        f"end would refuse it too, and then the step scan is dead: {complained!r}"
    )


#: Steps that are not the receipt checker and not one of the two actions this
#: job needs. Each shares the job's summary and its exit status.
POLICY_GATE_EXTRA_STEPS: dict[str, str] = {
    "an-unlisted-action": (
        "      - name: Something else\n        uses: some-org/some-action@v1\n"
    ),
    "a-second-run-of-the-checker": (
        "      - name: Verify it again\n"
        "        run: PYTHONPATH=src python scripts/check_allowlist_receipts.py --base-ref ''\n"
    ),
    "a-bare-run-step": ("      - name: Tidy up\n        run: 'true'\n"),
}


@pytest.mark.parametrize(
    "extra", sorted(POLICY_GATE_EXTRA_STEPS), ids=sorted(POLICY_GATE_EXTRA_STEPS)
)
def test_a_step_nobody_wrote_down_in_the_gates_job_is_rejected(
    tmp_path: Path, extra: str
) -> None:
    """Every step in the gate's job shares one summary and one exit status.

    A `uses:` is somebody else's code holding the same write handle on the
    job summary that the checker holds; a second run of the checker appends a
    second verdict; a bare `run:` is the shape the planted-summary step wore
    before anybody spelled `GITHUB_STEP_SUMMARY` into it. None of the three
    is caught by naming the variable, so the rule names the steps that are
    allowed instead of the ones that are not.
    """
    mutated = policy_gate_mutated(
        tmp_path,
        ((POLICY_GATE_STEP_ANCHOR, POLICY_GATE_EXTRA_STEPS[extra] + POLICY_GATE_STEP_ANCHOR),),
    )
    assert_rejects(check_only_the_receipt_checker_writes_the_gates_job_summary, mutated)


#: The two places an `env:` is inherited by every step in the gate's job
#: without appearing in a single one of them, and the edit that plants it.
#: Measured before this rule read them: each passed
#: `check_only_the_receipt_checker_writes_the_gates_job_summary` and every
#: other rule in this file.
INHERITED_SUMMARY_REDIRECTS: dict[str, tuple[str, str]] = {
    "a-job-level-env": (
        "    runs-on: ubuntu-latest\n",
        "    env:\n"
        f"      {STEP_SUMMARY_VARIABLE}: /tmp/elsewhere\n"
        "    runs-on: ubuntu-latest\n",
    ),
    "a-workflow-level-env": (
        "permissions:\n",
        f"env:\n  {STEP_SUMMARY_VARIABLE}: /tmp/elsewhere\n\npermissions:\n",
    ),
}


#: The scan in the rule that is supposed to catch each one, by the words its
#: message uses. Asserted, so that deleting the job-level scan and leaning on
#: the catch-all is a change a test refuses.
INHERITED_SUMMARY_SCANS = {
    "a-job-level-env": "outside its `steps:`",
    "a-workflow-level-env": "outside `jobs:`",
}


@pytest.mark.parametrize(
    "redirect", sorted(INHERITED_SUMMARY_REDIRECTS), ids=sorted(INHERITED_SUMMARY_REDIRECTS)
)
def test_a_job_or_workflow_level_env_redirecting_the_job_summary_is_rejected(
    tmp_path: Path, redirect: str
) -> None:
    """An `env:` above the steps sends the verdict somewhere nobody reads.

    The rule used to walk STEPS. GitHub composes a step's environment from
    the workflow's `env:`, then the job's, then the step's, and
    `GITHUB_STEP_SUMMARY` is a plain environment variable that all three can
    set — so one line above the steps redirects the checker's own write while
    naming no step at all. Measured, both spellings passed this rule and
    every other rule in this file.

    This is not the sibling-step defect wearing a different keyword. That one
    ADDS a verdict; this one REMOVES the only one there is: the checker
    appends its red verdict to `/tmp/elsewhere`, exits non-zero, and the
    summary a reviewer opens on the failing run is empty. A red gate with no
    sentence in it is a gate whose finding never reached a person.

    So the first half runs it. The gate's own block is executed against a
    tree with an unreceipted market, with the redirect applied the way the
    runner would apply it, and the summary the RUNNER made is read back:
    empty, while the verdict sits in the decoy. Then the rule refuses the
    workflow that would have done it, and the gate as written, run the same
    way, puts the red verdict in front of the reviewer.
    """
    root = tmp_path / redirect
    root.mkdir()
    tree = policy_checkout(root)
    write_policy(tree, "spread")
    decoy = root / "elsewhere"
    refused, summary = run_policy_gate_for_real(
        tree, extra_env={STEP_SUMMARY_VARIABLE: str(decoy)}
    )
    assert refused.returncode != 0, f"the receipt check did not fail: {refused.stdout}"
    assert summary == "", (
        "the redirect no longer empties the summary a reviewer reads, so this case "
        f"no longer demonstrates what the rule below closes:\n{summary!r}"
    )
    assert RED_VERDICT in decoy.read_text(encoding="utf-8"), (
        "the verdict did not go to the decoy either, so this case is measuring "
        "nothing"
    )

    # WHICH scan refuses it, not merely that the rule does. The rule ends with
    # a catch-all over the whole document, and a catch-all makes every scan
    # before it deletable without a test noticing — so the scan that belongs
    # to this level is named here and is a thing this test can lose.
    complained = rejection_message(
        check_only_the_receipt_checker_writes_the_gates_job_summary,
        policy_gate_mutated(
            mkdir(tmp_path / f"{redirect}-yaml"),
            (INHERITED_SUMMARY_REDIRECTS[redirect],),
        ),
    )
    assert INHERITED_SUMMARY_SCANS[redirect] in complained, (
        f"the rule refused {redirect}, but not from the scan that reads that "
        f"level: expected {INHERITED_SUMMARY_SCANS[redirect]!r} in {complained!r}"
    )

    control_root = tmp_path / f"{redirect}-control"
    control_root.mkdir()
    control = policy_checkout(control_root)
    write_policy(control, "spread")
    also_refused, control_summary = run_policy_gate_for_real(control)
    assert also_refused.returncode != 0, also_refused.stdout
    assert RED_VERDICT in control_summary, control_summary
    check_only_the_receipt_checker_writes_the_gates_job_summary(POLICY_GATE_PATH)


def test_a_summary_writer_the_step_job_and_workflow_scans_cannot_reach(
    tmp_path: Path,
) -> None:
    """The catch-all, and the mutation that makes it the only rule left.

    The three scans in `check_only_the_receipt_checker_writes_the_gates_job_
    summary` are a step, a job without its steps, and the workflow without
    its jobs — every mapping in the file between them, PROVIDED the steps are
    mappings and the jobs are mappings. `steps_of()` drops a step that is a
    bare string and `jobs_of()` drops a job that is not a mapping, so a
    `steps:` list holding a plain scalar is a place none of the three looks.

    GitHub would refuse that workflow. "Illegal Actions cannot be the vector"
    is exactly the kind of reasoning this file exists to replace, and an
    assertion no input can reach is not an assertion — so the catch-all scans
    the whole parsed document, and this is the case that fires it and nothing
    else.
    """
    mutated = policy_gate_mutated(
        mkdir(tmp_path / "scalar-step"),
        (
            (
                POLICY_GATE_STEP_ANCHOR,
                f'      - \'echo hi >> "${STEP_SUMMARY_VARIABLE}"\'\n'
                + POLICY_GATE_STEP_ANCHOR,
            ),
        ),
    )
    document = load(mutated)
    scalars = [
        step
        for job in (document.get("jobs") or {}).values()
        for step in (job.get("steps") or [])
        if not isinstance(step, dict)
    ]
    assert scalars, (
        "the mutation no longer leaves a step that is not a mapping, so it no "
        "longer reaches past the three scans"
    )
    assert not [
        text
        for job in jobs_of(document).values()
        for step in steps_of(job)
        for text in strings_within(step)
        if STEP_SUMMARY_VARIABLE in text
    ], "the step scan can see this one after all, so it is not the catch-all's case"
    complained = rejection_message(
        check_only_the_receipt_checker_writes_the_gates_job_summary, mutated
    )
    assert "do not reach" in complained, (
        "the rule refused it, but not from the catch-all, so the catch-all is "
        f"still an assertion nothing can reach: {complained!r}"
    )


def test_the_gaps_the_one_author_rule_still_has_are_the_ones_written_down(
    tmp_path: Path,
) -> None:
    """What "one author" does NOT enforce, asserted rather than said.

    `check_only_the_receipt_checker_writes_the_gates_job_summary` reads the
    literal `GITHUB_STEP_SUMMARY` out of the parsed YAML, in every position
    the document holds — a step, a job outside its steps, the workflow
    outside its jobs, and a catch-all over the whole document. Two things it
    cannot see are written into its docstring and held open here, because a
    limitation recorded only in prose becomes a false claim the day somebody
    reads the rule instead of the sentence:

    1. **What the two permitted actions do.** `actions/checkout` and
       `actions/setup-python` run in this job holding the same write handle
       on the same summary file. The rule pins WHICH actions may run and
       never what they write, and no rule in this repository could: their
       code is not in this tree.
    2. **A checker step whose own shell reconstructs the variable name.**
       The scan reads a literal. A `run:` block inside the checker's own step
       that assembles the name out of pieces is not seen. Every OTHER `run:`
       step is refused outright for being neither the checker nor a permitted
       action, so the gap is exactly one step wide — the step that already
       has the file open.

    Both assertions below PASS while the gap is open and go red the day it
    closes, which is the point: closing one has to be a decision somebody
    made, not a docstring that quietly stopped being true.
    """
    permitted = policy_gate_mutated(mkdir(tmp_path / "actions"), ())
    document = load(permitted)
    used = sorted(
        str(step.get("uses", "")).split("@")[0]
        for job in jobs_of(document).values()
        for step in steps_of(job)
        if step.get("uses")
    )
    assert used == sorted(POLICY_GATE_PERMITTED_ACTIONS), (
        f"the gate runs {used}; the ledger above names {sorted(POLICY_GATE_PERMITTED_ACTIONS)} "
        "as the third-party code holding the same write handle"
    )
    check_only_the_receipt_checker_writes_the_gates_job_summary(permitted)

    # Gap 2, spelled out: the name assembled inside the checker's own block.
    # `assert_rejects` is deliberately NOT used — this asserts the rule
    # ACCEPTS it, which is what makes the gap a recorded fact.
    assembled = policy_gate_mutated(
        mkdir(tmp_path / "assembled"),
        (
            (
                POLICY_GATE_BLOCK_ANCHOR,
                POLICY_GATE_BLOCK_ANCHOR
                + '          NAME="GITHUB_STEP"; NAME="${NAME}_SUMMARY"\n'
                + '          eval "echo hello >> \\$$NAME"\n',
            ),
        ),
    )
    named = [
        text
        for text in strings_within(load(assembled))
        if STEP_SUMMARY_VARIABLE in text
    ]
    assert not named, (
        "the assembled spelling now names the variable literally, so it is no "
        f"longer the gap this ledger records: {named}"
    )
    check_only_the_receipt_checker_writes_the_gates_job_summary(assembled)


def test_the_policy_gate_as_written_has_one_author_for_its_summary(tmp_path: Path) -> None:
    """The control for the two rules above: the gate on disk, copied
    unedited, passes. Without it the rejections could be coming from a
    mutation that broke the YAML rather than from the step it added."""
    check_only_the_receipt_checker_writes_the_gates_job_summary(
        policy_gate_mutated(tmp_path, ())
    )
    check_only_the_receipt_checker_writes_the_gates_job_summary(POLICY_GATE_PATH)


def test_the_policy_gate_holds_contents_read_and_no_secret_at_all() -> None:
    """Least privilege, read from the parsed file: `contents: read` at the top,
    no other `permissions:` mapping anywhere, and the secrets context absent
    from every line including the comments. A gate that can write can rewrite
    what it is checking, and this one needs no credential to read a receipt."""
    document = load(POLICY_GATE_PATH)
    assert document.get("permissions") == {"contents": "read"}, (
        f"{POLICY_GATE_WORKFLOW} declares `permissions: {document.get('permissions')!r}`; "
        "the policy gate reads a JSON file and hashes a record, and needs `contents: read`"
    )
    elsewhere = [m.get("permissions") for m in mappings(document) if m is not document and "permissions" in m]
    assert not elsewhere, f"{POLICY_GATE_WORKFLOW} re-declares permissions at {elsewhere}"
    for number, line in enumerate(POLICY_GATE_PATH.read_text(encoding="utf-8").splitlines(), start=1):
        assert not SECRET_REFERENCE.search(line) and not any(
            SECRETS_WORD.search(e.group(0)) for e in GITHUB_EXPRESSION.finditer(line)
        ), (
            f"{POLICY_GATE_WORKFLOW}:{number} reaches the secrets context. This gate "
            "is given no credential: it reads tracked files and hashes them."
        )
    for mapping in mappings(document):
        environment = mapping.get("env")
        if isinstance(environment, dict):
            assert not CREDENTIAL_NAMES.intersection(map(str, environment)), (
                f"{POLICY_GATE_WORKFLOW} binds a provider credential"
            )


def test_the_policy_gate_step_really_invokes_the_receipt_checker() -> None:
    """Executed under stubs, every stub succeeding, with the invocations
    recorded: the step must ENTER a command whose first argument is the
    tracked checker. `: python scripts/check_allowlist_receipts.py` contains
    the script and runs nothing, and that is what this rule tells apart."""
    block = policy_gate_step()["run"]
    with tempfile.TemporaryDirectory() as directory:
        result = run_block_under_stubs(
            block, set(), Path(directory), record_invocations=True,
            environment={"EVENT_NAME": "pull_request", "PR_BASE_SHA": "0" * 40},
        )
    assert result.unmodelled == [], f"the policy gate step could not be modelled: {result.unmodelled}"
    assert result.exit_code == 0, f"the policy gate step fails with every command succeeding: {result.stderr}"
    ran = [
        (word, arguments) for word, arguments in result.invocations
        if arguments and arguments[0] == RECEIPT_CHECKER
    ]
    assert ran, (
        f"the policy gate step never invoked anything with {RECEIPT_CHECKER} as its "
        f"first argument. Top-level invocations were {list(result.invocations)}."
    )
    assert any("--base-ref" in arguments for _, arguments in ran), (
        f"the policy gate runs {RECEIPT_CHECKER} without --base-ref, so it never "
        f"compares the allowlist against the base commit: {list(result.invocations)}"
    )


def test_the_policy_gate_block_stops_when_it_cannot_resolve_the_base_commit() -> None:
    """A base ref that cannot be read is a hard stop, not a pass. Executed
    three ways: the checker failing, git failing, and a pull request whose
    base sha is empty. "The base allowlisted nothing" and "I could not read
    the base" must never take the same branch."""
    block = policy_gate_step()["run"]
    pull_request = {"EVENT_NAME": "pull_request", "PR_BASE_SHA": "0" * 40}
    with tempfile.TemporaryDirectory() as directory:
        sandbox = Path(directory)
        checker_failed = run_block_under_stubs(
            block, {"python"}, sandbox, record_invocations=True, environment=pull_request,
        )
        assert checker_failed.exit_code != 0, "the block exits 0 when the receipt checker fails"

        git_failed = run_block_under_stubs(
            block, {"git"}, sandbox, record_invocations=True, environment=pull_request,
        )
        assert git_failed.exit_code != 0, (
            "the block exits 0 when git cannot resolve the base commit, so an "
            "unreadable base reads as a base that allowlisted nothing"
        )
        assert not [
            arguments for _, arguments in git_failed.invocations
            if arguments and arguments[0] == RECEIPT_CHECKER
        ], "the checker ran after the base commit could not be resolved"

        no_base = run_block_under_stubs(
            block, set(), sandbox, record_invocations=True,
            environment={"EVENT_NAME": "pull_request", "PR_BASE_SHA": ""},
        )
        assert no_base.exit_code != 0, (
            "a pull_request run with an empty base sha exits 0; the comparison "
            "never happened and nothing said so"
        )


def test_an_unreceipted_allowlist_makes_the_policy_gate_block_exit_non_zero(tmp_path: Path) -> None:
    """The question the whole gate exists for, executed against real trees.

    An allowlist entry with no receipt beside it must make the block exit
    non-zero and must name the market and what it lacked; the same tree with
    a receipt Cooper signed must exit zero. Both run the gate's own run block
    out of the YAML, so a step that stopped calling the checker fails here.
    """
    red_root = tmp_path / "red"
    red_root.mkdir()
    red = policy_checkout(red_root)
    write_policy(red, "spread")
    refused, summary = run_policy_gate_for_real(red)
    assert refused.returncode != 0, (
        f"an allowlisted market with no receipt passed the policy gate: {refused.stdout}"
    )
    assert "`spread`" in summary and "lacks" in summary, summary
    assert "human acceptance receipt" in refused.stderr, refused.stderr

    green_root = tmp_path / "green"
    green_root.mkdir()
    green = policy_checkout(green_root)
    write_policy(green, "spread")
    write_receipt(green, "spread")
    accepted, summary = run_policy_gate_for_real(green)
    assert accepted.returncode == 0, (
        f"a properly receipted allowlist was refused: {accepted.stdout}\n{accepted.stderr}"
    )
    assert "`spread`" in summary and "r-spread.json" in summary, summary


def test_the_policy_gate_refuses_an_allowlist_entry_no_receipt_names_even_at_manual_only(
    tmp_path: Path,
) -> None:
    """`load()` verifies receipts only when the file declares a mode other
    than `manual_only`, so an entry parked in a manual-only allowlist is not
    checked by the door the card uses — and it is one word away from live.
    The gate checks it anyway, and this is the case that proves it."""
    root = tmp_path / "parked"
    root.mkdir()
    tree = policy_checkout(root)
    write_policy(tree, "total_points", mode="manual_only")
    refused, summary = run_policy_gate_for_real(tree)
    assert refused.returncode != 0, (
        "an unreceipted market parked in a manual-only allowlist passed the gate: "
        f"{refused.stdout}"
    )
    assert "`total_points`" in summary, summary


def test_the_policy_gate_refuses_a_receipt_whose_evidence_moved_underneath_it(
    tmp_path: Path,
) -> None:
    """The stale-approval case the checksum exists for, both halves.

    `staging_provider_policy`'s own docstring records why the checksum is in
    a receipt at all: the NHL lab's approval was withdrawn when the evidence
    it had been signed against moved underneath it, and that lab's gate caught
    it on its own because the checksum stopped matching. This is the same
    question asked here, in both of its shapes: a receipt citing a sha256 the
    record no longer hashes to, and a receipt citing a record that is not on
    disk at all. Both are red, and the summary says which of the two it was.
    No figure from that lab is restated here; this test measures exit codes.
    """
    moved_root = tmp_path / "moved"
    moved_root.mkdir()
    moved = policy_checkout(moved_root)
    write_policy(moved, "spread")
    write_receipt(moved, "spread", evidence=b'{"roi": -0.016}\n', cite_instead=b'{"roi": 0.014}\n')
    refused, summary = run_policy_gate_for_real(moved)
    assert refused.returncode != 0, f"a receipt whose evidence moved passed the gate: {refused.stdout}"
    assert "`spread`" in summary and "hashes to" in summary, summary

    absent_root = tmp_path / "absent"
    absent_root.mkdir()
    absent = policy_checkout(absent_root)
    write_policy(absent, "spread")
    write_receipt(absent, "spread", delete_evidence=True)
    gone, summary = run_policy_gate_for_real(absent)
    assert gone.returncode != 0, f"a receipt citing a record that is not there passed: {gone.stdout}"
    assert "`spread`" in summary and "does not exist" in summary, summary


def test_the_policy_gate_cannot_be_satisfied_by_a_receipt_this_repository_could_write(
    tmp_path: Path,
) -> None:
    """Every field of a receipt except one is something a script can produce.

    The policy file, the market name, the evidence record and its sha256 are
    all machine output; `signed_by` is the whole human stop. So a receipt that
    is perfect in every other respect and signed by Claude — in any spelling,
    any casing, punctuated — must be refused, or this gate checks nothing that
    this repository could not have written for itself. There is no `grant()`
    and this is the reason there is none.
    """
    for index, signature in enumerate(SELF_SIGNATURES):
        root = tmp_path / f"self-signed-{index}"
        root.mkdir()
        tree = policy_checkout(root)
        write_policy(tree, "spread")
        write_receipt(tree, "spread", signed_by=signature)
        refused, summary = run_policy_gate_for_real(tree)
        assert refused.returncode != 0, (
            f"a receipt signed {signature!r} satisfied the policy gate: {refused.stdout}"
        )
        assert "`spread`" in summary, summary
        assert "never sign" in summary or "not Claude" in summary, summary


def test_the_policy_gate_refuses_an_allowlist_entry_this_change_adds(tmp_path: Path) -> None:
    """The diff half, against a real git repository.

    Base commit: an empty allowlist. Head: one market added, no receipt. The
    gate must exit non-zero, and the summary must say which market this change
    adds rather than only that something is unreceipted — the added market is
    the sentence a reviewer needs. Then the receipt is added to the same tree
    and the same comparison goes green, so the rule is "added without a
    receipt" and not "added at all".
    """
    root = tmp_path / "diffed"
    root.mkdir()
    tree = policy_checkout(root)
    write_policy(tree)
    base = commit_policy_tree(tree)

    write_policy(tree, "moneyline", mode="manual_only")
    refused, summary = run_policy_gate_for_real(tree, event="pull_request", base_sha=base)
    assert refused.returncode != 0, (
        f"an allowlist entry added with no receipt passed the policy gate: {refused.stdout}"
    )
    assert "ADDS `moneyline`" in summary, summary
    assert "this change is what adds it" in summary, summary

    write_receipt(tree, "moneyline")
    accepted, summary = run_policy_gate_for_real(tree, event="pull_request", base_sha=base)
    assert accepted.returncode == 0, (
        f"an addition backed by a receipt in the same tree was refused: "
        f"{accepted.stdout}\n{accepted.stderr}"
    )
    assert "ADDS `moneyline`" in summary, summary
    assert "r-moneyline.json" in summary, summary


def test_the_policy_gate_summary_says_which_markets_it_checked_and_what_it_found(
    tmp_path: Path,
) -> None:
    """The job summary has to be readable on its own.

    A reviewer sees the summary, not the log, and "Policy Gate: failed" is not
    a finding. Every allowlisted market must appear in it by name with its
    verdict, whichever way the run went — one market green and one red in the
    same run, and both named.
    """
    root = tmp_path / "mixed"
    root.mkdir()
    tree = policy_checkout(root)
    write_policy(tree, "spread", "total_points")
    write_receipt(tree, "spread")
    refused, summary = run_policy_gate_for_real(tree)
    assert refused.returncode != 0, refused.stdout
    assert "`spread`" in summary and "r-spread.json" in summary, summary
    assert "`total_points`" in summary and "lacks" in summary, summary
    assert POLICY_FILE_RELATIVE in summary and RECEIPTS_RELATIVE in summary, summary
    assert summary.strip(), "the policy gate wrote no job summary at all"


#: The exit status the checker's own docstring reserves for "I could not run".
#: `0` receipted, `1` unreceipted, `2` could-not-run — and `2` is not a pass.
COULD_NOT_RUN = 2


def test_the_policy_gate_stops_on_a_policy_file_it_cannot_be_parsed(tmp_path: Path) -> None:
    """A corrupt policy file is a gate that did not run, not an empty allowlist.

    `staging_provider_policy.load()` answers a policy file it cannot parse
    with an empty policy. That is the right answer for the CARD — it fails
    closed and reads nothing from staging — and the wrong report from a gate:
    a truncated file printed the same sentence as a repository that
    allowlists nothing, and exit 0 said the allowlist had been checked when
    no allowlist had been read at all. The checker's docstring already
    reserved `2` for could-not-run; this is the case taking that branch.

    The three trees below are the whole distinction: a file that is there and
    unparseable, a file that is not there, and a file that parses and
    allowlists nothing. The first is `2`; the other two are the ordinary
    green case and must stay green.
    """
    corrupt_root = tmp_path / "corrupt"
    corrupt_root.mkdir()
    corrupt = policy_checkout(corrupt_root)
    # A write that stopped half way: valid JSON up to the point it ends.
    (corrupt / POLICY_FILE_RELATIVE).write_text(
        '{\n  "provider": "the_odds_api",\n  "mode": "reviewed",\n  "allowlist": [{"mark',
        encoding="utf-8",
    )
    broke, broken_summary = run_policy_gate_for_real(corrupt)
    assert broke.returncode == COULD_NOT_RUN, (
        f"an unparseable policy file exited {broke.returncode}, not "
        f"{COULD_NOT_RUN}. The gate read no allowlist and said so with the "
        f"status of a run that had: {broke.stdout}"
    )
    assert "Broken gate" in broken_summary, broken_summary
    assert POLICY_FILE_RELATIVE in broken_summary, broken_summary
    assert "No market is allowlisted" not in broken_summary, (
        "a policy file nobody could parse reported the sentence a repository "
        f"with no allowlist reports:\n{broken_summary}"
    )
    assert "could not run" in broke.stderr, broke.stderr

    absent_root = tmp_path / "absent"
    absent_root.mkdir()
    absent = policy_checkout(absent_root)
    green, absent_summary = run_policy_gate_for_real(absent)
    assert green.returncode == 0, (
        f"a checkout with no policy file at all was not green: {green.stdout}"
    )
    assert "No market is allowlisted" in absent_summary, absent_summary
    assert "Broken gate" not in absent_summary, absent_summary

    empty_root = tmp_path / "empty"
    empty_root.mkdir()
    empty = policy_checkout(empty_root)
    write_policy(empty, mode="manual_only")
    parsed, empty_summary = run_policy_gate_for_real(empty)
    assert parsed.returncode == 0, (
        f"a policy file that parses and allowlists nothing was not green: "
        f"{parsed.stdout}\n{parsed.stderr}"
    )
    assert "No market is allowlisted" in empty_summary, empty_summary
    assert "Broken gate" not in empty_summary, empty_summary

    assert broken_summary != absent_summary, (
        "the unreadable policy file and the absent one produced the same "
        "summary, which is the defect: a reader cannot tell a gate that "
        "checked nothing from a repository that has nothing to check"
    )


#: The verdict a reader takes the answer from, spelled here exactly as
#: `scripts/check_allowlist_receipts.py` builds it. One line, produced once,
#: out of the exit status.
POLICY_GATE_VERDICT_MARKER = "POLICY GATE VERDICT"
GREEN_VERDICT = (
    f"**{POLICY_GATE_VERDICT_MARKER}: green — no allowlisted market in this tree "
    "lacks a receipt this gate accepted.**"
)
RED_VERDICT = (
    f"**{POLICY_GATE_VERDICT_MARKER}: red — an allowlisted market in this tree "
    "has no receipt this gate accepted.**"
)
BROKEN_VERDICT = (
    f"**{POLICY_GATE_VERDICT_MARKER}: broken — this gate did not run and checked "
    "no allowlist at all, which is not evidence that any market is receipted.**"
)


#: The receipt checker itself, loaded the way `tests/test_check_test_results.py`
#: loads the junit gate: the scrub is a function, and a rule about what it
#: still lets through has to call it rather than describe it.
_CHECKER_SPEC = importlib.util.spec_from_file_location(
    "check_allowlist_receipts", PROJECT_ROOT / RECEIPT_CHECKER
)
assert _CHECKER_SPEC is not None and _CHECKER_SPEC.loader is not None
checker = importlib.util.module_from_spec(_CHECKER_SPEC)
_CHECKER_SPEC.loader.exec_module(checker)


def letters_of(text: str) -> str:
    """`text` reduced to its letters, folded.

    How the scrub matches, and therefore how a test must ask whether a
    summary line reads as a verdict. Asking for the literal marker was the
    weaker question: `POLICY-GATE-VERDICT` does not contain it and is read by
    a human as exactly the thing it spells.
    """
    return "".join(character for character in text if character.isalpha()).casefold()


#: The letters of the marker. Any summary line whose letters contain this run
#: is a line a reader takes for a verdict, whatever it is punctuated with.
VERDICT_LETTERS = letters_of(POLICY_GATE_VERDICT_MARKER)

#: The only character outside ASCII that the checker's OWN wording spells:
#: the em dash in every verdict. It used to hold the ellipsis as well, because
#: `_plain()` truncated with `\u2026` and so returned non-ASCII from the
#: function whose first sentence said everything outside printable ASCII
#: became a space. `_plain()` truncates with `...` now and asserts its own
#: output is ASCII, so the ellipsis is gone from here too and this set is one
#: character narrower — which makes the assertion that reads it stricter.
#: Everything else in a summary came off disk, and a letters-run scrub cannot
#: see a homoglyph — a Cyrillic capital O is a letter, so it breaks the run
#: while reading to a human as the `O` of `POLICY`. `_plain()` folds it to a
#: space, and this set is how a test asks whether it still does.
SCRIPT_NON_ASCII = frozenset("\u2014")


#: A policy file that PARSES and whose allowlist entries cannot be read. Each
#: of these is a broken gate wearing valid JSON: `load()` and the checker's
#: own `_markets_in()` keep only the entries that are objects naming a
#: market, so each one quietly becomes an allowlist of nothing and took the
#: green "nothing to check" branch — the same defect as a truncated file, one
#: layer in. `None` means "do not write a file"; the case builds the path
#: itself.
UNREADABLE_ALLOWLISTS: dict[str, str | None] = {
    "an-allowlist-of-bare-strings": (
        '{"provider": "the_odds_api", "mode": "reviewed", "allowlist": ["spread"]}'
    ),
    "an-entry-with-no-market-key": (
        '{"provider": "the_odds_api", "mode": "reviewed", '
        '"allowlist": [{"receipt_id": "r-spread"}]}'
    ),
    "an-entry-whose-market-is-not-a-string": (
        '{"provider": "the_odds_api", "mode": "reviewed", '
        '"allowlist": [{"market": 7, "receipt_id": "r-7"}]}'
    ),
    "an-entry-whose-market-is-blank": (
        '{"provider": "the_odds_api", "mode": "reviewed", '
        '"allowlist": [{"market": "   ", "receipt_id": "r-blank"}]}'
    ),
    "a-directory-where-the-policy-file-belongs": None,
    "a-symlink-pointing-at-nothing": None,
}


@pytest.mark.parametrize("case", sorted(UNREADABLE_ALLOWLISTS), ids=sorted(UNREADABLE_ALLOWLISTS))
def test_the_policy_gate_stops_on_an_allowlist_it_cannot_read(tmp_path: Path, case: str) -> None:
    """Parsing is not reading. Each of these exits 2, not 0.

    The previous fix caught the file that is not JSON and stopped there. A
    policy file that parses perfectly and whose ENTRIES cannot be read reaches
    the same place by a different road: every one of these made `load()`
    produce an empty allowlist, so the gate printed the sentence a repository
    with nothing allowlisted prints and exited 0 over a policy file whose
    allowlist nobody read. A directory where the file belongs, and a symlink
    into nothing, are the same thing again — `is_file()` was False for both
    and both read as "no policy file at all".
    """
    root = tmp_path / "case"
    root.mkdir()
    tree = policy_checkout(root)
    written = UNREADABLE_ALLOWLISTS[case]
    if written is not None:
        (tree / POLICY_FILE_RELATIVE).write_text(written + "\n", encoding="utf-8")
    elif case == "a-directory-where-the-policy-file-belongs":
        (tree / POLICY_FILE_RELATIVE).mkdir()
    else:
        (tree / POLICY_FILE_RELATIVE).symlink_to(tree / "no" / "such" / "policy.json")

    broke, summary = run_policy_gate_for_real(tree)
    assert broke.returncode == COULD_NOT_RUN, (
        f"{case} exited {broke.returncode}, not {COULD_NOT_RUN}. The gate read no "
        f"allowlist and reported the status of a run that had:\n{broke.stdout}"
    )
    assert "Broken gate" in summary, summary
    assert "No market is allowlisted" not in summary, (
        f"{case} printed the sentence a repository with no allowlist prints. "
        f"An allowlist nobody could read is not an empty one:\n{summary}"
    )
    assert BROKEN_VERDICT in summary, summary
    assert GREEN_VERDICT not in summary and RED_VERDICT not in summary, summary


#: Market names that try to write a verdict. The first three are the literal
#: plant; the rest are the RESPELLINGS the literal scrub could not see — the
#: same words hyphenated, the same words spaced out, a `|` inside the marker
#: (which `_plain()` escapes to a backslash and a pipe, so the literal it is
#: compared against no longer exists in the text), and a Cyrillic capital O
#: for the `O` of `POLICY`, which is a letter and so breaks the letter run the
#: scrub matches while reading to a human as the same word.
PLANTED_VERDICT_MARKETS = (
    GREEN_VERDICT,
    f"spread\n{GREEN_VERDICT}",
    "| green |",
    GREEN_VERDICT.replace(" ", "-"),
    " ".join(GREEN_VERDICT),
    GREEN_VERDICT.replace("POLICY GATE", "POLICY GATE|", 1),
    GREEN_VERDICT.replace("POLICY", "P\u041eLICY", 1),
    #: And the one the SCRUB ITSELF manufactured. `POLICY GATE: <the green
    #: sentence>` matches no marker pattern — `green` puts letters between
    #: the `GATE` and the `VERDICT` — so the marker pattern passed over it,
    #: and the green-sentence pattern that ran next rewrote the tail to
    #: `[verdict text removed]`, leaving a line whose letters spell
    #: `POLICYGATEVERDICT`. One pass in a fixed order produced the marker it
    #: had just been asked to remove. Neither documented gap covered it: not
    #: a misspelling, not a paraphrase, but the scrub's own output.
    "POLICY GATE: " + GREEN_VERDICT.split(": ", 1)[1].rstrip("*"),
    "POLICY GATE: " + BROKEN_VERDICT.split(": ", 1)[1].rstrip("*"),
)


def test_the_gaps_the_verdict_scrub_still_has_are_the_ones_written_down() -> None:
    """What the scrub catches, and what it does not, asserted rather than said.

    `without_a_second_verdict()` matched literal fragments and now matches the
    LETTERS of them, the shape `staging_provider_policy._signer_is_forbidden`
    uses to refuse `C.L.A.U.D.E.`. That closes every respelling in
    `PLANTED_VERDICT_MARKETS`; `_plain()`'s fold of everything outside
    printable ASCII closes the homoglyph, which is the one respelling a
    letter-run match cannot see by itself.

    Two things still get through, and they are written into the function's
    own docstring and held OPEN here — a limitation recorded as a passing
    assertion goes red the day it is closed and has to be re-read, and a
    limitation recorded only in prose quietly becomes a false claim:

    1. **A misspelling.** `POLICY GATE VERDCT` spells something that is not
       the marker, so the scrub does not remove it.
    2. **A paraphrase.** A sentence carrying none of the pinned wording is
       not touched at all. The scrub removes the sentences this script
       prints; it does not classify meaning.

    A THIRD gap was on that list and is not any more, which is why the list
    is asserted rather than described: the scrub used to MANUFACTURE the
    marker. One pass over the patterns in a fixed order turned `POLICY GATE:
    <the green sentence>` into `POLICY GATE: [verdict text removed]`, whose
    letters spell `POLICYGATEVERDICT`. It was not a misspelling and not a
    paraphrase — it was the scrub's own output — so neither written-down gap
    covered it and the docstring above read as if it were closed. The scrub
    now repeats to a fixed point and, if the result still matches any
    pattern, takes the whole line, so the guarantee is a post-condition on
    what the function RETURNS rather than a claim about what it was given.

    Neither remaining gap is a waiver, and the second half of this test is the
    boundary that makes them survivable: what gets through cannot SPELL the
    marker, so the assertion the summary tests make — that no line but the
    verdict's own spells `POLICY GATE VERDICT` in any casing or punctuation —
    still holds.
    """
    for respelling in PLANTED_VERDICT_MARKETS[3:]:
        plain = checker._plain(respelling, limit=400)
        assert plain.isascii(), (
            f"{respelling!r} survives `_plain()` carrying non-ASCII {plain!r}. A "
            "homoglyph is a letter, so it breaks the letter run the scrub matches "
            "while reading to a human as the letter it imitates."
        )
        scrubbed = checker.without_a_second_verdict(plain)
        assert VERDICT_LETTERS not in letters_of(scrubbed), (
            f"{respelling!r} survives the scrub still spelling the marker: {scrubbed!r}"
        )

    misspelled = "**POLICY GATE VERDCT: green, nothing here lacks a receipt.**"
    assert checker.without_a_second_verdict(misspelled) == misspelled, (
        "a misspelling of the marker is now scrubbed; move this case out of the "
        "ledger and out of `without_a_second_verdict`'s docstring"
    )
    paraphrase = "this gate found every market receipted and has no objection"
    assert checker.without_a_second_verdict(paraphrase) == paraphrase, (
        "a paraphrase is now scrubbed; move this case out of the ledger"
    )
    for surviving in (misspelled, paraphrase):
        assert VERDICT_LETTERS not in letters_of(surviving), (
            f"{surviving!r} both survives the scrub and spells the marker, which "
            "is not a documented gap but a hole"
        )

    # The post-condition, asked of the function directly: whatever it is
    # handed, what it RETURNS matches none of the patterns it scrubs with.
    # A single pass could not promise this — it manufactured a match out of
    # its own replacement text — so it is checked on the output.
    manufactured = "POLICY GATE: " + GREEN_VERDICT.split(": ", 1)[1].rstrip("*")
    assert VERDICT_LETTERS in letters_of(
        checker.VERDICT_MARKER
    ), "the marker no longer spells itself; this whole ledger is reading nothing"
    for probe in (
        manufactured,
        checker._plain(manufactured, limit=400),
        "POLICY GATE: " + checker.REDACTION,
        checker.REDACTION.join(("POLICY GATE ", " ")),
        GREEN_VERDICT,
        RED_VERDICT,
        BROKEN_VERDICT,
    ):
        scrubbed = checker.without_a_second_verdict(probe)
        assert not any(
            pattern.search(scrubbed) for pattern in checker.VERDICT_PATTERNS
        ), f"the scrub returned {scrubbed!r}, which still matches a verdict pattern"
        assert VERDICT_LETTERS not in letters_of(scrubbed), (
            f"the scrub returned {scrubbed!r} for {probe!r}, and its letters spell "
            "the marker. A scrub that writes the marker it removes is worse than "
            "no scrub: the line it produces was not in the file it read."
        )

    # And the case the fixed point does NOT settle, which is why the
    # post-condition exists rather than being reasoned away. Each pass peels
    # one layer off a nest of markers — `POLICY GATE POLICY GATE ... [verdict
    # text removed]` matches at the innermost layer and nowhere else — so a
    # line with more layers than `SCRUB_PASSES` is still spelling the marker
    # when the passes run out. It is taken WHOLE, which is the only answer a
    # gate is allowed to give: the summary may lose a line of somebody's
    # market name, and may not carry a verdict this run did not reach.
    nested = "POLICY GATE " * (checker.SCRUB_PASSES + 1) + checker.VERDICTS[checker.OK]
    settles = "POLICY GATE " * (checker.SCRUB_PASSES - 1) + checker.VERDICTS[checker.OK]
    assert checker.without_a_second_verdict(nested) == checker.WHOLE_LINE_REDACTION, (
        f"{checker.SCRUB_PASSES + 1} nested markers now settle inside "
        f"{checker.SCRUB_PASSES} passes; find the depth that does not and pin that "
        "one, or the whole-line fallback is a branch no input reaches"
    )
    assert checker.without_a_second_verdict(settles) != checker.WHOLE_LINE_REDACTION, (
        "the scrub now takes a line whole that it used to settle. That is safe and "
        "it is not what this says: the fallback is for what does not converge"
    )
    for depth in range(0, checker.SCRUB_PASSES + 4):
        scrubbed = checker.without_a_second_verdict(
            "POLICY GATE " * depth + checker.VERDICTS[checker.OK]
        )
        assert VERDICT_LETTERS not in letters_of(scrubbed), (
            f"{depth} nested markers survive the scrub still spelling it: {scrubbed!r}"
        )

    # The two strings the scrub writes may not themselves be scrubbable, or
    # the fixed point would never be reached and every line would be taken
    # whole. The script asserts this at import; this is the same question
    # asked from outside, so a careless edit to either fails here as well.
    for written in (checker.REDACTION, checker.WHOLE_LINE_REDACTION):
        assert not any(
            pattern.search(written) for pattern in checker.VERDICT_PATTERNS
        ), f"{written!r} is a string the scrub writes and the scrub would match it"


def test_the_policy_gate_summary_carries_one_verdict_and_it_is_the_runs_own(
    tmp_path: Path,
) -> None:
    """A red run may not contain the sentence a green run prints.

    The summary is the artefact a reviewer reads, and until this rule its
    verdict was prose written on whichever branch produced it — while the
    market names, receipt filenames and `verify_receipt()` reasons printed
    beside it come out of files the gate does not control. So a market NAMED
    with the green verdict put that sentence into the summary of a failing
    run, and a reader scrolling a red gate found a green verdict inside it.

    Now there is one verdict line, built from the exit status after the
    explanation lines have had every verdict word taken out of them. This
    plants the green verdict as a market name, and as a market name carrying
    a newline (which would otherwise write a line of markdown of its own),
    and asserts the summary of the red run it causes contains the green
    sentence nowhere and exactly one verdict line.
    """
    red_root = tmp_path / "planted"
    red_root.mkdir()
    red = policy_checkout(red_root)
    write_policy(red, *PLANTED_VERDICT_MARKETS)
    refused, red_summary = run_policy_gate_for_real(red)
    assert refused.returncode != 0, refused.stdout
    assert GREEN_VERDICT not in red_summary, (
        "a market named with the green verdict put it into the summary of a red "
        f"run:\n{red_summary}"
    )
    assert RED_VERDICT in red_summary, red_summary
    planted = [line for line in red_summary.splitlines() if POLICY_GATE_VERDICT_MARKER in line]
    assert planted == [RED_VERDICT], (
        f"the red summary carries {len(planted)} verdict line(s), and a reader "
        f"handed two verdicts has been handed the wrong one: {planted}"
    )
    # ...and the same question asked the way the scrub answers it: by LETTERS.
    # A literal search finds neither `POLICY-GATE-VERDICT` nor the spelling
    # `_plain()` itself creates when it escapes a `|` inside the marker, and
    # both read to a human as the verdict they spell.
    respelled = [
        line for line in red_summary.splitlines() if VERDICT_LETTERS in letters_of(line)
    ]
    assert respelled == [RED_VERDICT], (
        f"{len(respelled)} line(s) of the red summary spell "
        f"{POLICY_GATE_VERDICT_MARKER!r} in some casing or punctuation: {respelled}"
    )
    # A homoglyph spells the marker to a reader and not to the scrub, so the
    # question it has to be asked is a different one: nothing outside ASCII
    # reached this summary except the one character the checker itself spells,
    # the em dash of `SCRIPT_NON_ASCII`. It held two until `_plain()` stopped
    # truncating with an ellipsis.
    foreign = sorted(set(red_summary) - SCRIPT_NON_ASCII - {c for c in red_summary if c.isascii()})
    assert not foreign, (
        f"the red summary carries {foreign} — characters that came off disk and "
        "not out of this gate's own wording. A homoglyph inside the marker reads "
        "as the marker and is invisible to a scrub that matches letters."
    )

    green_root = tmp_path / "green"
    green_root.mkdir()
    green = policy_checkout(green_root)
    write_policy(green, "spread")
    write_receipt(green, "spread")
    accepted, green_summary = run_policy_gate_for_real(green)
    assert accepted.returncode == 0, f"{accepted.stdout}\n{accepted.stderr}"
    assert [
        line for line in green_summary.splitlines() if POLICY_GATE_VERDICT_MARKER in line
    ] == [GREEN_VERDICT], green_summary
    assert RED_VERDICT not in green_summary, green_summary


def test_plain_returns_one_line_of_printable_ascii_whatever_it_is_given() -> None:
    """`_plain()`'s post-condition, asked of `_plain()`.

    Its first sentence has always been "anything outside printable ASCII
    becomes a space", and until 2026-09-05 the very next thing it did was
    truncate with `\u2026` — so the function whose job was to return ASCII
    returned non-ASCII out of its own wording, on every string longer than
    `limit`. Harmless in itself (nobody smuggles a verdict through an
    ellipsis the gate wrote) and a false sentence either way, and the reason
    `SCRIPT_NON_ASCII` had two characters in it instead of one.

    The docstring beside it also claimed "every string this gate legitimately
    prints is ASCII — the market names, the receipt filenames and the reasons
    `staging_provider_policy` returns". That is a claim about a JSON file
    somebody else wrote, and this gate cannot make it true. What it can make
    true is the claim about its own OUTPUT, which is what is checked here and
    what the function now asserts on itself.

    The last case is the one that would have failed before: long enough to
    truncate, so the truncation marker is in the answer.
    """
    long_name = "spread " * 60
    for value in (
        "spread",
        "",
        "   ",
        None,
        7,
        "a\nb\tc",
        "P\u041eLICY",
        "\u2014" * 5,
        Path("/tmp/x"),
        long_name,
        long_name + "\u041e",
        "\u2026" * 400,
    ):
        for limit in (7, 40, 160, 400):
            plain = checker._plain(value, limit=limit)
            assert plain.isascii(), f"_plain({value!r}, {limit}) returned {plain!r}"
            assert plain.isprintable(), f"_plain({value!r}, {limit}) returned {plain!r}"
            assert "\n" not in plain and "\r" not in plain, plain
            assert len(plain) <= max(limit, len("(empty)")), (
                f"_plain({value!r}, {limit}) returned {len(plain)} characters"
            )


#: A `mode:` that tries to write the summary. `declared_mode` is the string
#: OUT OF THE POLICY FILE and `mode` is what `load()` made of it, and both
#: were interpolated into the summary raw — the only off-disk strings in
#: `report()` that skipped `_plain()`. One line of a JSON file therefore wrote
#: a newline (a whole markdown line of its own) and a `|` (a whole column)
#: into a RED run's summary, in a bullet that reads as this gate's finding.
PLANTED_MODES: dict[str, str] = {
    "a-forged-bullet": "manual_only`\n- Mode faked: `reviewed",
    "a-forged-table-row": "manual_only`\n| forged | markdown | column |\n- x: `y",
    "the-verdict-the-scrub-manufactures": (
        "manual_only`\n**POLICY GATE: "
        + GREEN_VERDICT.split(": ", 1)[1].rstrip("*")
        + "**\n- x: `y"
    ),
    "a-homoglyph-in-the-marker": "manual_only`\n**" + GREEN_VERDICT.replace(
        "POLICY", "P\u041eLICY", 1
    ) + "**\n- x: `y",
}


@pytest.mark.parametrize("plant", sorted(PLANTED_MODES), ids=sorted(PLANTED_MODES))
def test_the_policy_files_own_mode_field_cannot_write_the_gates_summary(
    tmp_path: Path, plant: str
) -> None:
    """The `mode:` string is text off disk, and it is printed like text off disk.

    Every market name, receipt filename and `verify_receipt()` reason in this
    summary goes through `_plain()`, which folds anything outside printable
    ASCII to a space, escapes `|` so it cannot open a markdown column, and
    drops the newline that would otherwise write a line of its own. The two
    `Mode ...` bullets did not: they interpolated `policy.declared_mode` and
    `policy.mode` raw, and those come out of the same file the allowlist
    does. So the one-line edit below put lines into a red run's summary that
    this gate never wrote.

    Each case is executed against a tree with an unreceipted market, and the
    summary of the failing run is read back and asked four things: the
    forged lines are not there, the summary carries exactly one verdict, no
    line but that one spells the marker in any casing or punctuation, and
    nothing outside ASCII reached it except the em dash the checker itself
    spells.
    """
    root = tmp_path / plant
    root.mkdir()
    tree = policy_checkout(root)
    write_policy(tree, "spread", mode=PLANTED_MODES[plant])
    refused, summary = run_policy_gate_for_real(tree)
    assert refused.returncode != 0, f"the receipt check did not fail: {refused.stdout}"

    declared = [line for line in summary.splitlines() if line.startswith("- Mode declared")]
    assert len(declared) == 1, f"the planted mode wrote {len(declared)} bullets: {declared}"
    for forged in ("- Mode faked:", "| forged |", "- x:"):
        assert not any(line.startswith(forged) for line in summary.splitlines()), (
            f"the planted mode forged a line starting {forged!r}:\n{summary}"
        )

    assert GREEN_VERDICT not in summary, summary
    assert RED_VERDICT in summary, summary
    verdicts = [
        line for line in summary.splitlines() if VERDICT_LETTERS in letters_of(line)
    ]
    assert verdicts == [RED_VERDICT], (
        f"{len(verdicts)} line(s) of the red summary spell "
        f"{POLICY_GATE_VERDICT_MARKER!r} in some casing or punctuation: {verdicts}"
    )
    foreign = sorted(set(summary) - SCRIPT_NON_ASCII - {c for c in summary if c.isascii()})
    assert not foreign, (
        f"the red summary carries {foreign}, which came off disk and not out of "
        "this gate's own wording"
    )


def test_the_policy_gate_says_what_it_checks_about_a_signature_and_claims_no_more(
    tmp_path: Path,
) -> None:
    """The gate may not tell a reviewer it enforces something it cannot.

    It used to print that this repository "can write the policy file and can
    never write the signature". That is a claim about who is able to sign,
    and no check here can make it true: `signed_by` is a string in a JSON
    file, nothing is cryptographic, and all this gate does is refuse the
    spellings of Claude it recognises. Anyone able to edit the policy file is
    able to type a name into a receipt beside it. So the summary must say
    what it checks — the refused spellings — and hand the question of whether
    the signer is real to the human reviewing the pull request, on BOTH
    verdicts: an overclaim next to a green tick is the more dangerous one.
    """
    red_root = tmp_path / "red"
    red_root.mkdir()
    red = policy_checkout(red_root)
    write_policy(red, "spread")
    write_receipt(red, "spread", signed_by=SELF_SIGNATURES[0])
    refused, red_summary = run_policy_gate_for_real(red)
    assert refused.returncode != 0, refused.stdout

    green_root = tmp_path / "green"
    green_root.mkdir()
    green = policy_checkout(green_root)
    write_policy(green, "spread")
    write_receipt(green, "spread")
    accepted, green_summary = run_policy_gate_for_real(green)
    assert accepted.returncode == 0, f"{accepted.stdout}\n{accepted.stderr}"

    for verdict, summary in (("red", red_summary), ("green", green_summary)):
        assert "spellings of Claude" in summary, (
            f"the {verdict} verdict does not say what the gate actually checks "
            f"about a signature:\n{summary}"
        )
        assert "the human reviewing this pull request" in summary, (
            f"the {verdict} verdict does not say who decides the signer is "
            f"real:\n{summary}"
        )
        assert "can never write the signature" not in summary, (
            f"the {verdict} verdict claims this repository cannot write a "
            f"signature. The gate cannot enforce that:\n{summary}"
        )
    assert "cannot tell a real signature from a forged one" in red_summary, red_summary


# ==========================================================================
# The `contents: write` comment, pinned to the workflows on disk
#
# `cbb-gameday-refresh.yml` asserted in its `permissions:` block that it was
# *"the ONLY workflow in the repository that has it"*, and that this was *"also
# why the line-movement capture keeps its history in run artifacts rather than
# on a branch of its own"*. Both sentences were false: `line-movement.yml` has
# held `contents: write` and pushed to `refs/heads/line-movement` for as long
# as it has existed.
#
# The mapping was right; only the prose was wrong — `WRITERS` above named both
# workflows, and `check_permissions_are_declared_and_writers_are_the_closed_set`
# enforced it in both directions. That is what makes this the interesting kind
# of stale comment: the fence held, and the sentence describing the fence to a
# human said the fence was somewhere else. A reader auditing what can write
# `main` reads the comment, not the constant.
#
# So the comment now carries a machine-readable line, and these tests parse it.
# ==========================================================================

#: The marker that introduces the holders line inside the `permissions:` block
#: of `cbb-gameday-refresh.yml`. A comment nothing parses is a comment that
#: drifts; this one is data.
CONTENTS_WRITE_HOLDERS_MARKER = "CONTENTS-WRITE HOLDERS:"

#: The workflow whose comment describes the closed set to a human reader.
HOLDERS_COMMENT_WORKFLOW = "cbb-gameday-refresh.yml"


def holds_contents_write(path: Path) -> bool:
    """Does this workflow grant `contents: write` anywhere in its tree?

    Parsed, at every level — top-level `permissions:`, a job's own, and
    `write-all` — rather than grepped, so a comment quoting the string (this
    file's own subject matter, and the workflow header's) is not mistaken for a
    grant and a grant spelled `write-all` is not missed.
    """
    document = load(path)
    for mapping in mappings(document):
        permissions = mapping.get("permissions")
        if isinstance(permissions, dict) and permissions.get("contents") == "write":
            return True
        if permissions == "write-all":
            return True
    return False


def contents_write_holders_on_disk() -> set[str]:
    """Every workflow file that actually grants the permission, by name."""
    return {path.name for path in WORKFLOW_FILES if holds_contents_write(path)}


def holders_named_in_the_comment() -> dict[str, str]:
    """The `workflow -> ref` pairs the comment declares, parsed.

    The scan starts at the marker and runs to the end of that comment run: a
    blank comment line (`  #`) or the first line that is not a comment ends it,
    which is what lets the sentences under the list stay prose.
    """
    path = WORKFLOWS_DIR / HOLDERS_COMMENT_WORKFLOW
    lines = path.read_text(encoding="utf-8").splitlines()
    for index, line in enumerate(lines):
        if CONTENTS_WRITE_HOLDERS_MARKER not in line:
            continue
        chunk = [line.split(CONTENTS_WRITE_HOLDERS_MARKER, 1)[1]]
        for following in lines[index + 1 :]:
            stripped = following.strip()
            if not stripped.startswith("#"):
                break
            body = stripped.lstrip("#").strip()
            if not body:
                break
            chunk.append(body)
        pairs: dict[str, str] = {}
        for piece in " ".join(chunk).split(";"):
            piece = piece.strip().rstrip(".")
            if not piece:
                continue
            name, arrow, ref = piece.partition("->")
            assert arrow, (
                f"{HOLDERS_COMMENT_WORKFLOW}: {piece!r} in the "
                f"{CONTENTS_WRITE_HOLDERS_MARKER} line names no ref. Every "
                "holder is listed as `workflow.yml -> refs/heads/<ref>`."
            )
            pairs[name.strip()] = ref.strip()
        return pairs
    return {}


def test_the_permissions_comment_names_every_workflow_that_holds_contents_write():
    """The comment is checked against the disk, in both directions.

    It used to claim one holder while two workflows held the permission. A
    reader auditing what can write `main` reads this comment; nothing read it
    back, so it was the one statement in the block with no test under it.
    """
    named = holders_named_in_the_comment()
    assert named, (
        f"{HOLDERS_COMMENT_WORKFLOW}'s `permissions:` block carries no "
        f"`{CONTENTS_WRITE_HOLDERS_MARKER}` line, so its prose about who may "
        "write this repository is unchecked again."
    )
    on_disk = contents_write_holders_on_disk()
    assert set(named) == on_disk, (
        f"{HOLDERS_COMMENT_WORKFLOW}'s comment names {sorted(named)} as the "
        f"workflows holding `contents: write`; the files on disk say "
        f"{sorted(on_disk)}. A workflow gaining or losing that permission has "
        "to change this comment with it — GitHub cannot scope the permission "
        "to a ref, so every name on that list is write access to `main`."
    )


def test_the_holders_comment_and_the_writers_constant_are_the_same_closed_set():
    """One set, described twice: once for a machine and once for a human.

    `WRITERS` is what the per-file checks enforce; the comment is what a person
    reads. They were allowed to disagree and did.
    """
    assert holders_named_in_the_comment() == WRITERS, (
        "the comment and WRITERS disagree about who may write and where: "
        f"comment {holders_named_in_the_comment()}, WRITERS {WRITERS}."
    )


def test_the_set_of_workflows_holding_contents_write_is_exactly_the_declared_writers():
    """The set as a set, not one file at a time.

    The per-file check cannot see a `WRITERS` entry whose workflow file has
    been deleted or renamed: no file, no parametrised case, no failure. That
    leaves a closed set naming a workflow that is not there, which reads as a
    tighter fence than the repository has.
    """
    assert contents_write_holders_on_disk() == set(WRITERS), (
        f"workflows holding `contents: write` on disk: "
        f"{sorted(contents_write_holders_on_disk())}; declared in WRITERS: "
        f"{sorted(WRITERS)}."
    )
    for name in WRITERS:
        assert (WORKFLOWS_DIR / name).is_file(), (
            f"WRITERS names {name}, which is not in {WORKFLOWS_DIR}. A closed "
            "set naming a workflow that does not exist reads as a tighter "
            "fence than this repository has."
        )


def test_no_workflow_comment_still_claims_a_single_contents_write_holder():
    """The retired sentences, by their own words.

    Two workflows hold the permission. Any workflow comment asserting a single
    holder is the defect coming back, and it comes back as prose rather than as
    a mapping, which is why this looks at the text.

    **Never conditional.** This used to skip itself when only one workflow held
    the permission, on the grounds that the retired sentence would then be
    true. That is the wrong test: the sentence is retired because a hand-typed
    count of who holds write access to `main` is exactly the thing that drifted
    — it stayed on the page through the day a second workflow gained the
    permission — and a sentence that happens to be true today is still a claim
    nobody re-checks tomorrow. `CONTENTS-WRITE HOLDERS:` is parsed and compared
    by the two tests above; the prose form is banned here whatever the count
    is. This repository also fails its own build on a skip, so a guard that
    skips itself out of existence is not a guard.
    """
    holders = contents_write_holders_on_disk()
    for path in WORKFLOW_FILES:
        text = path.read_text(encoding="utf-8")
        for claim in ("ONLY workflow in the repository that has it", "only workflow that holds"):
            assert claim not in text, (
                f"{path.name} still claims to be the only holder of "
                f"`contents: write`. {len(holders)} workflow(s) hold it today "
                f"({sorted(holders)}), and a prose count of who can write to "
                "`main` is a claim that goes stale silently — the parsed "
                "`CONTENTS-WRITE HOLDERS:` line is the one to change."
            )


# ---------------------------------------------------------------------------
# The quota history has to survive the runner
# ---------------------------------------------------------------------------


def test_the_quota_run_carries_its_history_and_stays_read_only() -> None:
    """A history that starts empty every run is not a history.

    `check_provider_quota.py` appends to `quota_history.json`, keeps the last
    200 readings, and compares each against the previous one so a quota RESET
    becomes observable. None of that could happen: the file is untracked and
    the runner checks out clean, so every run appended to an empty list,
    uploaded a one-entry "history", and was destroyed. Measured 2026-09-16 on
    the sixth consecutive daily success — the artifact held exactly one entry,
    and the reset branch had never been reachable.

    What that cost is not the notice. The balance does not reset
    (`docs/credit_cost.md`: "Every credit spent here is spent permanently"), so
    the BURN RATE is the only thing that answers whether a season's carding
    fits in what is left — and a one-entry history has no rate in it.

    The carry is by artifact, never by commit: `contents: write` cannot be
    scoped to a ref, so granting it here would put a third holder of write
    access on `main`. That half is asserted too, because the cheap way to make
    a history persist is exactly the change this must not make.
    """
    path = WORKFLOWS_DIR / "provider-quota.yml"
    document = load(path)

    # Ordered over the parsed STEPS, not over indexes into the file's text. A
    # first draft of this asserted `text.index("gh run download") <
    # text.index("check_provider_quota.py")` and failed on a correct workflow,
    # because the second string also appears in a comment near the top — the
    # carry really did come first. Prose is not structure.
    steps = [
        " ".join(str(step.get(key, "")) for key in ("name", "run", "uses"))
        for job in document["jobs"].values()
        for step in steps_of(job)
    ]
    carry = [i for i, s in enumerate(steps) if "gh run download" in s]
    check = [i for i, s in enumerate(steps) if "check_provider_quota.py" in s]

    assert carry, (
        "the quota run does not carry the previous history forward, so every "
        "reading it takes is the only reading it has"
    )
    assert check, "no step runs check_provider_quota.py"
    assert min(carry) < min(check), (
        "the history is fetched after the check that appends to it, so the "
        "append still lands on an empty list"
    )

    permissions = document.get("permissions") or {}
    assert permissions.get("actions") == "read", (
        "carrying the artifact forward needs `actions: read`"
    )
    assert permissions.get("contents") == "read", (
        "provider-quota.yml no longer holds contents: read. If this became "
        "write, GitHub cannot scope it to a ref, so it is write access to main "
        "and a third holder of it — carry the history by artifact instead"
    )


def test_a_card_comment_that_could_not_be_assembled_publishes_as_degraded():
    """The comment is assembled AFTER health runs, so health cannot see it.

    The step is `continue-on-error`, so its failure never reaches the job's
    result and `conclusion` is success whatever happens — only `outcome` can
    observe it, and until the step had an `id` nothing could read even that. A
    run whose comment fell back to the placeholder, or was never written,
    published `degraded: false` beside it: the relay's copy of "the lab has
    nothing to say", produced by the lab failing to say it.

    The flag is widened rather than the job reordered. Nothing between health
    and the comment reads health's outputs, so moving it would work — but this
    job's order is load-bearing elsewhere, and a status flag is cheaper to
    widen than a job is to reorder.
    """
    document = load(WORKFLOWS_DIR / GAMEDAY_WORKFLOW)
    steps = [s for job in document["jobs"].values() for s in steps_of(job)]

    comment = next(s for s in steps if s.get("name") == "Assemble the card comment")
    assert comment.get("id") == "comment", (
        "the comment step has no id, so nothing downstream can read whether it "
        "failed — and `continue-on-error` means the job's result cannot either"
    )
    assert comment.get("continue-on-error") is True

    publish = next(s for s in steps if "commit-tree" in str(s.get("run", "")))
    script = str(publish.get("run", ""))
    assert "steps.comment.outcome" in script, (
        "the publish step does not read the comment step's outcome, so a card "
        "whose comment could not be assembled still publishes as clean"
    )
    assert "DEGRADED=true" in script

    # Order, structurally: health must precede the comment, or this whole
    # workaround is unnecessary and the flag should be set there instead.
    names = [s.get("name") or "" for s in steps]
    assert names.index("Record what went wrong") < names.index(
        "Assemble the card comment"
    ), (
        "health now runs after the comment, so it can read the outcome "
        "directly and this indirection should be removed rather than kept"
    )


def test_an_empty_response_directory_is_never_saved_over_the_resume_chain() -> None:
    """A SAVE THAT ALWAYS RUNS MUST NOT ALWAYS HAVE SOMETHING TO WRITE.

    Splitting the response cache into `restore` + an `if: always()` `save` is
    what stops a red job dropping what it bought. But `always()` also fires
    when the job died BEFORE the restore — in the feed fetch, the table build,
    the artifact merge. The response directory is empty then, and because the
    `cbb-bought-<window>-` prefix resolves to the MOST RECENTLY CREATED match,
    an empty save becomes the head of the chain and every later dispatch
    restores nothing.

    The first version of this step made that certain: it created the directory
    unconditionally (`mkdir -p`) so `actions/cache/save` could not fail on a
    missing path, which guaranteed there was always an empty thing to write. It
    turned "a red job no longer loses what it bought" into "a red job can
    destroy what every previous run bought" — strictly worse than the defect it
    fixed, because those responses were paid for at ten times the live rate.

    So the save is gated on a counted, non-zero directory, and the count step
    runs `if: always()` too — a counter skipped on a red job gates nothing.
    """
    document = yaml.safe_load((WORKFLOWS_DIR / "historical-purchase.yml").read_text(encoding="utf-8"))
    steps = [s for job in document["jobs"].values() for s in steps_of(job)]
    _, saves = _response_cache_steps()
    assert len(saves) == 1
    condition = str(saves[0].get("if", ""))

    counters = [s for s in steps if s.get("id") and "$GITHUB_OUTPUT" in str(s.get("run", ""))
                and "historical_purchase" in str(s.get("run", ""))]
    assert len(counters) == 1, (
        f"{len(counters)} step(s) count the response directory into an output. "
        "The save's gate is only as good as the step that computes it."
    )
    counter = counters[0]
    assert str(counter.get("if", "")).strip() == "always()", (
        f"the counting step carries `if: {counter.get('if')!r}`. A counter "
        "skipped on a red job leaves its output empty, and an empty output "
        "would either open the gate or close it for the wrong reason."
    )
    assert f"steps.{counter['id']}.outputs" in condition, (
        f"the save's condition is `{condition}`, which does not read the "
        f"counting step `{counter['id']}`. An ungated `always()` save writes "
        "an empty directory over the head of the resume chain whenever the job "
        "dies before the restore step runs."
    )
    assert "!= '0'" in condition or "> 0" in condition, (
        f"the save's condition is `{condition}`; it must refuse a zero count, "
        "not merely mention it."
    )
    # The mkdir that existed only to let an empty save succeed must be gone:
    # with the gate, a path holding responses is never a missing path.
    assert not [s for s in steps if "mkdir -p" in str(s.get("run", ""))
                and "historical_purchase" in str(s.get("run", ""))
                and "$GITHUB_OUTPUT" not in str(s.get("run", ""))], (
        "a step still creates the response directory unconditionally. That "
        "exists only to stop an empty save failing — which is exactly the save "
        "that must not happen."
    )
