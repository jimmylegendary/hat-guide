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
