"""Learning directives: Markdown exercises, derivations and Python walkthroughs."""
from __future__ import annotations

import json
import math
import re
import shlex
import subprocess
import sys
from html import escape

from markdown_it.token import Token
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import PythonLexer

from feynman import diagnostics

CONTAINERS = ("walkthrough", "question", "hint", "explanation", "derivation", "derive-step")
QUESTION_TYPES = ("multiple-choice", "numeric", "prediction", "programming")
OPTIONS = {
    "walkthrough": {"title"},
    "question": {"title", "type", "answer", "tolerance"},
    "hint": {"title"},
    "explanation": {"title"},
    "derivation": {"title"},
    "derive-step": {"title"},
}
PREFIXES = {"walkthrough": "walk-", "question": "q-", "derivation": "der-"}


def params(info: str) -> tuple[dict, list[str]]:
    name, _, remainder = info.strip().partition(" ")
    values, errors = {}, []
    if not remainder.strip():
        return values, errors
    body = remainder.strip()
    if not (body.startswith("{") and body.endswith("}")):
        return values, ["expected options in {...}"]
    try:
        parts = shlex.split(body[1:-1])
    except ValueError as exc:
        return values, [str(exc)]
    for part in parts:
        if part.startswith("#") and re.fullmatch(r"#[A-Za-z0-9_-]+", part):
            key, value = "id", part[1:]
            if not value.startswith(PREFIXES.get(name, "\0")) or value == PREFIXES.get(name):
                errors.append(f"{name} ids must start with {PREFIXES.get(name, 'no supported prefix')}")
        elif "=" in part:
            key, value = part.split("=", 1)
            if key not in OPTIONS.get(name, set()):
                errors.append(f"unknown {name} option {key!r}")
        else:
            errors.append(f"invalid option {part!r}")
            continue
        if key in values:
            errors.append(f"duplicate option {key!r}")
        values[key] = value
    return values, errors


def _new(kind, original=None, **meta):
    token = Token(kind, "", 0, map=original.map if original else None,
                  level=original.level if original else 0)
    token.meta.update(meta)
    return token


def _end(tokens, i):
    start = tokens[i]
    close = start.type.removesuffix("_open") + "_close"
    return next(j for j in range(i + 1, len(tokens))
                if tokens[j].type == close and tokens[j].level == start.level)


def _choices(tokens, start, end):
    """Read exactly one flat Markdown task list, without consuming prose."""
    choices, i = [], start + 1
    while i < end:
        if tokens[i].type != "list_item_open":
            raise ValueError("choices must be a flat task list")
        stop = _end(tokens, i)
        item = tokens[i + 1:stop]
        if [t.type for t in item] != ["paragraph_open", "inline", "paragraph_close"]:
            raise ValueError("each choice must be one Markdown paragraph")
        inline = item[1]
        match = re.fullmatch(r"\[([ xX])\][ \t]+(.+)", inline.content, re.S)
        if not match:
            raise ValueError("mark each choice with - [ ] or - [x]")
        choices.append((match[1].lower() == "x", inline, match[2]))
        i = stop + 1
    if not 2 <= len(choices) <= 12 or sum(correct for correct, _, _ in choices) != 1:
        raise ValueError("multiple-choice requires 2–12 choices and exactly one [x]")
    return choices


def _question(token, body):
    spec, errors = params(token.info)
    qtype = spec.get("type", "multiple-choice")
    if qtype not in QUESTION_TYPES:
        errors.append(f"unknown question type {qtype!r}")
    answer, tolerance = None, 0.0
    if qtype == "numeric":
        try:
            answer = float(spec["answer"])
            tolerance = float(spec.get("tolerance", "0"))
            if not math.isfinite(answer) or not math.isfinite(tolerance) or tolerance < 0:
                raise ValueError
        except (KeyError, ValueError):
            errors.append("numeric question requires a finite answer and nonnegative finite tolerance")
    elif "answer" in spec or "tolerance" in spec:
        errors.append("answer and tolerance are only for numeric questions")
    direct = [t for t in body if t.level == token.level + 1]
    solutions = [t for t in direct if t.type == "container_explanation_open"]
    if len(solutions) != 1:
        errors.append("question requires exactly one nested ::: explanation")
    if not any(t.type == "paragraph_open" for t in direct[:1]):
        errors.append("question must start with a Markdown prompt")
    lists = [i for i, t in enumerate(body) if t.level == token.level + 1 and t.type == "bullet_list_open"]
    correct_index = None
    if qtype == "multiple-choice":
        if len(lists) != 1:
            errors.append("multiple-choice requires exactly one top-level task list")
        else:
            start = lists[0]
            end = _end(body, start)
            try:
                choices = _choices(body, start, end)
                options = [_new("learning_options_open")]
                for i, (correct, inline, content) in enumerate(choices, 1):
                    inline.content = content
                    if correct:
                        correct_index = i
                    options += [_new("learning_option_open", index=i), inline,
                                _new("learning_option_close")]
                options += [_new("learning_options_close")]
                body = body[:start] + options + body[end + 1:]
            except ValueError as exc:
                errors.append(str(exc))
    token.meta.update(spec=spec, errors=errors, qtype=qtype, answer=answer,
                      tolerance=tolerance, correct_index=correct_index)
    if "id" in spec:
        token.meta["id"] = spec["id"]
    # Place the response control before the first hint/solution.
    first = next((i for i,t in enumerate(body) if t.level == token.level + 1
                  and t.type in ("container_hint_open", "container_explanation_open")), len(body))
    response = _new("learning_response", token, **token.meta)
    return body[:first] + [response] + body[first:]


def fold(state):
    """Fold walkthrough code before notebook discovery; preserve other Markdown.

    Inline choices remain actual inline tokens, so MathML, references and
    Markdown formatting are handled by the same parser as normal prose.
    """
    tokens = state.tokens

    def visit(start, stop, parent=None):
        out, i = [], start
        while i < stop:
            tok = tokens[i]
            name = tok.type.removeprefix("container_").removesuffix("_open")
            if not (tok.type == f"container_{name}_open" and name in CONTAINERS):
                out.append(tok)
                i += 1
                continue
            end = _end(tokens, i)
            spec, errors = params(tok.info)
            tok.meta.update(spec=spec, errors=errors)
            if "id" in spec:
                tok.meta["id"] = spec["id"]
            expected_parent = {"hint": "question", "explanation": "question", "derive-step": "derivation"}.get(name)
            if expected_parent and parent != expected_parent:
                errors.append(f"{name} must be nested directly in {expected_parent}")
            if name == "walkthrough":
                body = tokens[i + 1:end]
                trace = _new("walkthrough", tok, **tok.meta)
                if len(body) == 1 and body[0].type == "fence" and body[0].info.strip() in ("python", "{python}"):
                    trace.content = body[0].content
                else:
                    errors.append("walkthrough expects exactly one fenced Python block")
                out.append(trace)
            else:
                body = visit(i + 1, end, name)
                if name == "question":
                    body = _question(tok, body)
                if name == "derivation":
                    steps = [t for t in body if t.type == "container_derive-step_open" and t.level == tok.level + 1]
                    if len(steps) < 2:
                        errors.append("derivation requires at least two nested ::: derive-step blocks")
                out.extend([tok, *body, tokens[end]])
            i = end + 1
        return out

    state.tokens = visit(0, len(tokens))


def _run(code):
    try:
        proc = subprocess.run([sys.executable, "-m", "feynman._walkthrough"],
                              input=code, text=True, capture_output=True,
                              timeout=30, check=False)
    except subprocess.TimeoutExpired:
        raise ValueError("walkthrough exceeded 30 seconds") from None
    if proc.returncode:
        raise ValueError(proc.stderr.strip()[-800:] or "walkthrough worker failed")
    return json.loads(proc.stdout)


def warning(token, env, message):
    line = token.map[0] + 1 + env.get("line_offset", 0) if token.map else None
    diagnostics.warn(message, source=env.get("source"), line=line)


def validate(tokens, env):
    for tok in tokens:
        for error in tok.meta.get("errors", []) if tok.type != "learning_response" else []:
            warning(tok, env, error)


def _json(value):
    return escape(json.dumps(value, ensure_ascii=True, separators=(",", ":"), allow_nan=False), quote=True)


def _title(token, default, target=None):
    spec = token.meta.get("spec", {})
    title = escape(spec.get("title") or default)
    return f"{escape(target.marker)} · {title}" if target else title


def _id(token):
    return f' id="{escape(token.meta["id"], quote=True)}"' if token.meta.get("id") else ""


def _display(value):
    return escape(json.dumps(value, ensure_ascii=False, separators=(", ", ": ")))


def _array(frame):
    if frame["array"] is None:
        return ""
    return "".join(f'<li class="{"active" if i in frame["active"] else ""}"><small>{i}</small>'
                   f'<span>{_display(value)}</span></li>'
                   for i, value in enumerate(frame["array"]))


def _variables(frame):
    return "".join(f'<div><dt>{escape(key)}</dt><dd>{_display(value)}</dd></div>'
                   for key, value in frame["variables"].items())


def render_walkthrough(token, target, cache, env):
    title = _title(token, "Algorithm walkthrough", target)
    start = f'<figure class="learning-card walkthrough"{_id(token)}><figcaption>{title}</figcaption>'
    if token.meta["errors"]:
        return start + '<p role="alert">Invalid walkthrough.</p></figure>'
    try:
        frames = cache.get("_walkthrough.py", token.content, lambda: _run(token.content))
    except (OSError, ValueError) as exc:
        warning(token, env, f"walkthrough: {exc}")
        return start + f'<p role="alert">Walkthrough failed: {escape(str(exc))}</p></figure>'
    first = frames[0]
    # Per-line spans let the runtime synchronise a single source line.
    source_lines = token.content.splitlines()
    highlighted = highlight(token.content, PythonLexer(stripnl=False), HtmlFormatter(nowrap=True)).splitlines()
    if len(highlighted) != len(source_lines):
        highlighted = [escape(line) for line in source_lines]
    code = "\n".join(f'<span data-line="{i}" class="{"active" if i == first["line"] else ""}">'
                     f'<span class="walk-line-number" aria-hidden="true">{i}</span>{line}</span>'
                     for i, line in enumerate(highlighted, 1))
    transcript = "".join(
        f'<li><strong>Line {frame["line"]}.</strong> {escape(frame["note"])}'
        f'<dl class="walk-variables">{_variables(frame)}</dl>'
        + (f'<ol class="walk-array" aria-label="Array state">{_array(frame)}</ol>' if frame["array"] is not None else "")
        + "</li>" for frame in frames
    )
    return (start + f'<div data-walkthrough="{_json(frames)}">'
            f'<pre class="walk-code highlight" aria-label="Python source"><code>{code}</code></pre>'
            f'<div class="walk-state"><ol class="walk-array" aria-label="Array state"'
            f'{" hidden" if first["array"] is None else ""}>{_array(first)}</ol>'
            f'<dl class="walk-variables" aria-label="Variables">{_variables(first)}</dl>'
            f'<p class="walk-note" aria-live="polite">{escape(first["note"])}</p></div>'
            '<div class="learning-controls" data-enhance hidden>'
            '<button type="button" data-prev>Previous</button>'
            f'<input type="range" min="0" max="{len(frames)-1}" value="0" aria-label="Walkthrough step">'
            f'<output aria-live="polite">Step 1 of {len(frames)}</output>'
            '<button type="button" data-next>Next</button></div>'
            f'<details class="walk-transcript"><summary>All {len(frames)} recorded steps</summary>'
            f'<ol>{transcript}</ol></details></div></figure>')


def render_question_open(token, target):
    title = _title(token, "Check your understanding", target)
    return (f'<section class="learning-card question"{_id(token)} data-question="{escape(token.meta["qtype"])}">'
            f'<header class="learning-title">{title}</header>')


def render_response(token):
    m = token.meta
    if m["errors"]:
        return '<p role="alert">Invalid exercise configuration.</p>'
    qtype = m["qtype"]
    if qtype in ("prediction", "programming"):
        label = "Your prediction" if qtype == "prediction" else "Your code"
        return (f'<label class="learning-response">{label}'
                '<textarea rows="4" autocapitalize="off" autocorrect="off" spellcheck="false"></textarea></label>')
    if qtype == "numeric":
        response = '<label class="learning-response">Your answer <input type="number" step="any" inputmode="decimal" enterkeyhint="done" disabled></label>'
        data = {"answer": m["answer"], "tolerance": m["tolerance"]}
        solution = f'{m["answer"]:g}' + (f' (± {m["tolerance"]:g})' if m["tolerance"] else "")
    else:
        response = ""
        data = {"correct": m["correct_index"]}
        solution = f'Option {m["correct_index"]}'
    return (response + f'<div class="learning-controls" data-check="{_json(data)}" data-enhance hidden>'
            '<button type="button">Check answer</button><output aria-live="polite"></output></div>'
            f'<details class="learning-answer"><summary>Reveal answer</summary><p>{solution}</p></details>')


def render_derivation_open(token, target):
    return (f'<section class="learning-card derivation"{_id(token)}>'
            f'<header class="learning-title">{_title(token, "Step-by-step derivation", target)}</header>')


def render_derivation_close():
    return ('<div class="learning-controls" data-derive-controls hidden>'
            '<button type="button" data-reset>Reset</button>'
            '<output aria-live="polite"></output>'
            '<button type="button" data-reveal>Reveal next step</button>'
            '<button type="button" data-all>Show all</button></div></section>')
