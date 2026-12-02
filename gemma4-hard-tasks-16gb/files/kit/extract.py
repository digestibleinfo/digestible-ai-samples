"""One extraction routine for BOTH models. Takes the raw reply text and returns (html, notes).
Rule: a COMPLETE page is <!doctype html ...> up to its own </html> (or <html> followed by <head>/<body>, up to its own </html>).
The LAST complete page in the reply wins, wherever it sits: fenced block, unfenced text, tool-call markup
(<parameter name="...">, <file>, <artifact> tags), a JSON string, or HTML-escaped text. Prose that merely mentions <html> never
starts a page. A page whose newlines and quotes are still JSON-escaped (literal \\n and \\") is decoded, and that is noted.
If no complete page exists, the last page start (doctype/<html>+<head|body>) up to the end of its source is taken and the note says it
has no closing </html>; if that does not exist either, the longest fenced block that holds <canvas or <script is taken.
A truncated reply is NOT repaired: the runner marks it failed before it ever calls this.
"""
import html as _html, json, re

PAGE = re.compile(r"(<!doctype\s+html[^>]*>.*?</html>|<html\b[^>]*>\s*<(?:head|body)\b.*?</html>)", re.S | re.I)
START = re.compile(r"<!doctype\s+html|<html\b[^>]*>\s*<(?:head|body)\b", re.I)
PARAM = re.compile(r"<(parameter|arg_value|content|file_text|file_content|contents|file|artifact|html_file|document)\b[^>]*>(.*?)</\1>", re.S)


def _json_unescape(s):
    s = s.replace('\\"', '"').replace("\\n", "\n").replace("\\t", "\t").replace("\\r", "").replace("\\/", "/")
    s = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), s)
    return s.replace("\\\\", "\\")


def _sources(text):
    """(kind, body, position of the body in the reply)"""
    out = [("reply text", text, 0)]
    for m in re.finditer(r"```[ \t]*[A-Za-z0-9_+-]*[ \t]*\r?\n(.*?)```", text, re.S): out.append(("fenced block", m.group(1), m.start(1)))
    m = re.search(r"```[ \t]*[A-Za-z0-9_+-]*[ \t]*\r?\n((?:(?!```).)*)$", text, re.S)
    if m: out.append(("unclosed fence", m.group(1), m.start(1)))
    for m in PARAM.finditer(text): out.append(("tool markup / wrapper tag", m.group(2), m.start(2)))
    for m in re.finditer(r'"((?:[^"\\]|\\.){200,})"', text, re.S):
        try: out.append(("JSON string", json.loads('"' + m.group(1) + '"'), m.start(1)))
        except Exception: pass
    if "&lt;" in text and "<html" not in text.lower() and "<!doctype" not in text.lower():
        out.append(("html-escaped text", _html.unescape(text), 0))
    return out


def extract_html(text):
    notes = []
    if not text or not text.strip(): return "", ["empty reply"]
    best = None   # (position, kind, page)
    for kind, body, pos in _sources(text):
        for m in PAGE.finditer(body):
            key = pos + m.start()
            if best is None or key >= best[0]: best = (key, kind, m.group(1))
    if best:
        kind, page = best[1], best[2]
        notes.append("source: " + kind + ", last complete page")
    else:
        cand = None
        for kind, body, pos in _sources(text):
            for m in START.finditer(body):
                if cand is None or pos + m.start() >= cand[0]: cand = (pos + m.start(), kind, body[m.start():])
        if cand: kind, page = cand[1], cand[2]; notes += ["source: " + kind, "page has no closing </html>"]
        else:
            fenced = [b for k, b, p in _sources(text) if k in ("fenced block", "unclosed fence") and re.search(r"<canvas|<script", b, re.I)]
            if not fenced: return "", ["no page found in the reply"]
            page = max(fenced, key=len); notes += ["source: fenced block without doctype", "page has no closing </html>"]
    if page.count("\n") <= 2 and (page.count("\\n") >= 5 or re.match(r"<!doctype[^>]*>\s*\\n", page, re.I)):
        page = _json_unescape(page); notes.append("decoded a JSON-escaped page")
    return page.strip() + "\n", notes
