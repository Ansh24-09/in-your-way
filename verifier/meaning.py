"""Checks that a rewritten prompt still says what the user's rough prompt said.

These checks are rule-based. They catch lost facts, dropped "don't"s, invented
technologies and numbers, and padding. They cannot judge subtle shifts in
meaning; the live evals (see verify.py --live) use a judge model for that.
"""
import re

ENGINEERING_TERMS = """acceptance criteria|api|architecture|asynchronous|authentication|authorization|
backward compatib\\w*|boundary|cache|caching|component|concurren\\w*|configuration|constraint|crud|
data model|debounce|dependenc\\w*|deploy\\w*|deterministic|edge case|endpoint|error handling|
functional requirement|idempoten\\w*|implement\\w*|index\\w*|input validation|integration|interface|invariant|
latency|memoiz\\w*|middleware|migration|module|non-functional|null|optimi[sz]\\w*|pagina\\w*|parameter|
performance|persist\\w*|pipeline|profil\\w*|query|queries|race condition|refactor\\w*|regression|render\\w*|
reproduc\\w*|requirement|responsive|root cause|scalab\\w*|schema|scope|server-side|client-side|session|
specification|stack trace|state management|test coverage|throughput|unit test\\w*|validat\\w*|viewport"""
ENGINEERING_RE = re.compile(r"\b(?:%s)s?\b" % ENGINEERING_TERMS.replace("\n", ""), re.I)

# Naming one of these commits the user to a choice, so it must come from them.
TECH = """react|next\\.js|vue|angular|svelte|tailwind|bootstrap|typescript|django|flask|fastapi|express|rails|
laravel|spring boot|postgres(?:ql)?|mysql|sqlite|mongodb|redis|firebase|supabase|dynamodb|kafka|rabbitmq|docker|
kubernetes|terraform|aws|azure|gcp|vercel|netlify|heroku|graphql|grpc|oauth|jwt|stripe|auth0|pandas|pytorch|
tensorflow|playwright|cypress|jest|pytest|webpack|vite"""
TECH_RE = re.compile(r"\b(?:%s)\b" % TECH.replace("\n", ""), re.I)

# Text after these words is a stated guess or a question, not an instruction.
HEDGE_RE = re.compile(r"assum|open question|not specified|unspecified|unclear|clarif|confirm|to be decided|"
                      r"\be\.g\.|for example|such as|if (?:applicable|used|present)|unless|\?", re.I)
HEADING_RE = re.compile(r"^\s*(?:#{1,6}\s+(.+)|\*\*([^*]+)\*\*:?\s*$|([A-Z][\w /-]{2,40}):\s*$|<([a-z_]+)>\s*$)")
SECTION_RE = re.compile(r"^\s*(?:#{1,6}\s+\S|\*\*[^*]+\*\*|[A-Z][\w /-]{2,40}:(?:\s|$)|<[a-z_]+>)", re.M)

URL_RE = re.compile(r"https?://[^\s)>\"']+")
PATH_RE = re.compile(r"(?<![\w/])(?:[\w.-]*/)+[\w.-]+|\b[\w-]+\.(?:py|js|ts|tsx|jsx|json|css|html|md|csv|sql|java|go|rs|ya?ml|txt|pdf)\b")
IDENT_RE = re.compile(r"\b(?:[a-z]+(?:[A-Z][a-z0-9]+)+|[a-z0-9]+(?:_[a-z0-9]+)+)\b")
QUOTED_RE = re.compile(r"[\"“`]([^\"”`\n]{2,80})[\"”`]")
NUMBER_RE = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)*")


NUMBER_WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()


def norm(text):
    return re.sub(r"\s+", " ", text.replace("’", "'").replace("“", '"').replace("”", '"')).lower()


def committed_text(text):
    """The rewrite without the lines that are marked as assumptions, examples or questions."""
    keep, hedged_section = [], False
    for line in text.splitlines():
        if HEADING_RE.match(line):
            hedged_section = bool(HEDGE_RE.search(line))
        if not hedged_section and not HEDGE_RE.search(line):
            # List markers are layout, not numbers the rewrite made up.
            keep.append(re.sub(r"^\s*\d+[.)]\s+", "", line))
    return "\n".join(keep)


def literals(text):
    """Things that must survive word for word: URLs, paths, identifiers, quoted text, numbers."""
    found = []
    for rx in (URL_RE, PATH_RE, IDENT_RE):
        found += [m.group(0).rstrip(".,;:") for m in rx.finditer(text)]
    found += [m.group(1) for m in QUOTED_RE.finditer(text)]
    found += [m.group(0) for m in NUMBER_RE.finditer(text)]
    return list(dict.fromkeys(found))


def has_literal(literal, text):
    if NUMBER_RE.fullmatch(literal):
        plain = literal.replace(",", "")
        word = NUMBER_WORDS[int(plain)] if plain.isdigit() and int(plain) < len(NUMBER_WORDS) else None
        return any(m.group(0).replace(",", "") == plain for m in NUMBER_RE.finditer(text)) or bool(
            word and re.search(rf"\b{word}\b", text, re.I))
    return norm(literal) in norm(text)


def check_rewrite(original, rewritten, must_keep=(), must_not=(), expect_terms=True):
    """Return a list of (level, code, message). Level is 'fail' or 'warn'."""
    out = []
    if not rewritten.strip():
        return [("fail", "empty", "The rewrite is empty.")]

    for lit in literals(original):
        if not has_literal(lit, rewritten):
            out.append(("fail", "lost-literal", f"The rewrite lost {lit!r} from the original."))
    for item in must_keep:
        if not re.search(item["pattern"], norm(rewritten), re.I):
            out.append(("fail", "lost-meaning", f"The rewrite lost: {item['what']}."))
    committed = committed_text(rewritten)
    for item in must_not:
        # Line by line, so that "^" in a pattern finds an instruction at the start of any line.
        if any(re.search(item["pattern"], norm(line).strip(), re.I) for line in committed.splitlines()):
            out.append(("fail", "changed-meaning", f"The rewrite wrongly says: {item['what']}."))

    known = {m.group(0).lower() for m in TECH_RE.finditer(original)}
    for tech in sorted({m.group(0).lower() for m in TECH_RE.finditer(committed)} - known):
        out.append(("fail", "invented-tech", f"The rewrite requires {tech!r}, which the user never mentioned."))
    for num in dict.fromkeys(m.group(0) for m in NUMBER_RE.finditer(committed)):
        if not has_literal(num, original):
            out.append(("warn", "invented-number", f"The rewrite states the number {num}, which the user never gave."))

    if norm(rewritten).strip() == norm(original).strip():
        out.append(("fail", "unchanged", "The rewrite is the same as the original."))
    limit = max(1500, 8 * len(original))
    if len(rewritten) > limit:
        out.append(("warn", "too-long", f"The rewrite is {len(rewritten)} characters; {limit} is the limit for this input."))
    if expect_terms:
        if len(SECTION_RE.findall(rewritten)) < 2:
            out.append(("warn", "no-structure", "The rewrite has fewer than two labelled sections."))
        before = {m.group(0).lower() for m in ENGINEERING_RE.finditer(original)}
        after = {m.group(0).lower() for m in ENGINEERING_RE.finditer(rewritten)}
        if len(after - before) < 2:
            out.append(("fail", "plain-wording", "The rewrite adds fewer than two engineering terms."))
    return out
