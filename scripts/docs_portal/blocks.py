"""HTML blocks shared by the two portal editions."""
from html import escape
import keyword
import re

# Only token classes add markup. Unmatched characters and token values share
# the same escaping path so the clipboard receives the original source.
LEXEMES = re.compile(r'''(?P<string>"(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*')|(?P<comment>\#[^\n]*)|(?P<number>\b\d+(?:\.\d+)?\b)|(?P<word>[\w$.-]+)|(?P<punct>[{}\[\]:=|<>])''')
WORDS = {
    "python": set(keyword.kwlist),
    "json": {"true", "false", "null"},
    "yaml": {"true", "false", "null"},
    "bash": {"python", "python3", "cd", "git", "cat", "export", "for", "in", "do", "done"},
}


def highlight(source, lang):
    pieces = []
    end = 0
    for match in LEXEMES.finditer(source):
        pieces.append(escape(source[end:match.start()]))
        token = match.group()
        kind = match.lastgroup
        end = match.end()
        if kind == "word":
            if token in WORDS[lang]:
                kind = "keyword"
            elif lang == "yaml" and source[end:end+1] == ":":
                kind = "key"
            else:
                kind = None
        value = escape(token)
        pieces.append(f'<span class="tok-{kind}">{value}</span>' if kind else value)
    return "".join(pieces) + escape(source[end:])


def code_panel(items, block, copy_label):
    tabs, panels = [], []
    for i, item in enumerate(items):
        suffix = f"{block}-{i}"
        selected = str(i == 0).lower()
        hidden = "" if i == 0 else " hidden"
        tabs.append(f'<button type="button" role="tab" id="tab-{suffix}" aria-controls="panel-{suffix}" aria-selected="{selected}">{escape(item["label"])}</button>')
        panels.append(f'<pre role="tabpanel" id="panel-{suffix}" aria-labelledby="tab-{suffix}" tabindex="0"{hidden}><code>{highlight(item["code"], item["lang"])}</code></pre>')
    return ('<div class="code-panel"><div class="code-tools"><div role="tablist" aria-label="Code">' + "".join(tabs)
            + f'</div><button class="copy">{copy_label}</button></div>' + "".join(panels) + '</div>')


ICONS = {
    "note": "M12 11v6m0-11v2 M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0",
    "tip": "M9 18h6m-5 3h4 M9 16c0-3-4-3-4-8a7 7 0 0 1 14 0c0 5-4 5-4 8z",
    "important": "M12 2l10 10-10 10L2 12z M12 7v6m0 2v2",
    "warning": "M12 3l10 18H2z M12 9v5m0 2v2",
    "contract": "M5 3h10l4 4v14H5z M14 3v6h5 M8 14l2 2 5-5",
}


def callout(item, lang, expand):
    kind = item["kind"]
    icon = f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{ICONS[kind]}"/></svg>'
    return (f'<aside class="note callout-{kind}">{icon}<div><b>{expand(item["title"][lang])}</b>'
            f'<p>{expand(item["body"][lang])}</p></div></aside>')


def table(headers, rows, caption):
    headings = "".join(f'<th scope="col">{h}</th>' for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>" for row in rows)
    return f'<div class="table-wrap" tabindex="0"><table><caption>{caption}</caption><thead><tr>{headings}</tr></thead><tbody>{body}</tbody></table></div>'


def expand_text(value, metric):
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", escape(value))
    return re.sub(r"\[\[(VD\w+)\]\]", lambda m: metric(m[1]), text)


def authored_sections(row, lang, expand, explorer, panels):
    """Yield only author-supplied content. Generated page furniture is added by build."""
    def annotated(item, text):
        if "code_ref" in item:
            ident = escape(item["code_ref"])
            text += f' <a class="ref" data-code-ref="{ident}" href="{explorer}#{ident}">{ident}</a>'
        return text

    def prose(item):
        return annotated(item, expand(item[lang]))

    def body(part):
        html = [f"<p>{prose(item)}</p>" for item in part.get("paragraphs", [])]
        if "bullets" in part:
            html.append("<ul>" + "".join(f"<li>{prose(i)}</li>" for i in part["bullets"]) + "</ul>")
        if "steps" in part:
            steps = []
            for step in part["steps"]:
                if "title" in step:
                    text = f'<strong>{expand(step["title"][lang])}</strong> {expand(step["body"][lang])}'
                    text = annotated(step, text)
                else:
                    text = prose(step)
                steps.append(f"<li>{text}</li>")
            html.append('<ol class="step-trace">' + "".join(steps) + "</ol>")
        if "math" in part:
            math = part["math"]
            derivation = ""
            if "derivation" in math:
                items = "".join(f"<li>{prose(i)}</li>" for i in math["derivation"])
                derivation = f'<ol class="math-steps">{items}</ol>'
            html.append(f'<figure class="math-block"><code>{expand(math["formula"])}</code>'
                        f'<figcaption>{expand(math["caption"][lang])}</figcaption>{derivation}</figure>')
        if "table" in part:
            grid = part["table"]
            html.append(table([expand(c) for c in grid["headers"][lang]],
                              [[expand(c) for c in r[lang]] for r in grid["rows"]],
                              expand(grid["caption"][lang])))
        for items in ([part["code_block"]] if "code_block" in part else [], part.get("code_tabs", [])):
            if items:
                html.append(code_panel(items, next(panels), "Copy" if lang == "en" else "복사"))
        notes = ([part["callout"]] if "callout" in part else []) + part.get("callouts", [])
        html.extend(callout(i, lang, expand) for i in notes)
        return "".join(html)

    def render(part):
        return escape(part["id"]), expand(part["title"][lang]), body(part)

    for section in row["sections"]:
        yield (*render(section), [render(sub) for sub in section.get("subsections", [])])
