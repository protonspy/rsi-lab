"""Defensive security tasks: safe input handling, authentication checks, detection and triage.

Hidden cases mix normal inputs with hostile ones, so a solution must both work and resist.
"""

import base64
import binascii
import hashlib
import hmac
import html
import ipaddress
import json
import math
import posixpath
import re
import shlex
from collections import defaultdict
from urllib.parse import quote, unquote, urlsplit

from rsilab.tasks.base import CheckRegistry

tasks = CheckRegistry("cyber")
WORDS = [
    "alpha",
    "beta",
    "gamma",
    "delta",
    "report",
    "invoice",
    "photo",
    "readme",
    "config",
    "index",
    "notes",
    "backup",
]
USERS = ["ana", "bruno", "carla", "diego", "elena", "fabio", "guest", "root", "admin", "deploy"]


def ip(rng) -> str:
    return ".".join(str(rng.randint(1, 254)) for _ in range(4))


# --- input handling --------------------------------------------------------------------------------


def _paths(rng, base):
    names = [f"{rng.choice(WORDS)}/{rng.choice(WORDS)}.txt" for _ in range(4)]
    evil = ["../etc/passwd", "a/../../x", "/etc/passwd", "..", f"../{posixpath.basename(base)}2/x",
            "a/b/../../../../root", "x\x00.txt", f"{base}/{rng.choice(WORDS)}", base, "./a//b", "", ".", "a/..", "...", "..a/b"]  # fmt: skip
    return [(p,) for p in names + evil]


@tasks.add(
    "safe_join", "safe_join(name)",
    "A file server stores files under `{base}`. Given a user-supplied relative `name`, return the "
    "normalized absolute POSIX path (no `.` or `..` parts, no doubled slashes), or None when the name "
    "is absolute, contains a NUL character, or leads outside `{base}`. The folder `{base}` itself is "
    "allowed. Do not touch the file system.",
    _paths, base=["/srv/files", "/var/www/data", "/home/app/uploads", "/data"],
)  # fmt: skip
def _safe_join(name, base):
    if name.startswith("/") or "\0" in name:
        return None
    full = posixpath.normpath(posixpath.join(base, name))
    return full if full == base or full.startswith(base + "/") else None


def _archive(rng):
    good = [f"{rng.choice(WORDS)}/{rng.choice(WORDS)}{i}.txt" for i in range(6)]
    evil = [
        "../x",
        "/etc/cron.d/x",
        "a/../../b",
        "C:\\windows\\x",
        "..\\..\\x",
        "ok/../fine",
        "a\\b",
        "c:x",
    ]
    return [(rng.sample(good + evil, rng.randint(1, 10)),) for _ in range(12)] + [([],)]


@tasks.add(
    "zip_entries", "safe_entries(names)",
    "Before extracting an archive, filter its entry names. Treat both `/` and `\\` as separators. Drop "
    "a name when it starts with a separator, starts with a drive letter such as `C:`, or when any of "
    "its parts is `..`. Return the names that are kept, unchanged and in the original order.",
    _archive,
)  # fmt: skip
def _safe_entries(names):
    kept = []
    for name in names:
        flat = name.replace("\\", "/")
        if not (flat.startswith("/") or re.match(r"[A-Za-z]:", flat) or ".." in flat.split("/")):
            kept.append(name)
    return kept


def _uploads(rng, limit, allowed):
    kinds = allowed + ["exe", "php", "sh"]
    names = [f"{rng.choice(WORDS)} {rng.choice(WORDS)}.{rng.choice(kinds)}" for _ in range(6)]
    evil = [f"../../x.{allowed[0]}", f"shell.php.{allowed[0]}", f"a.{allowed[0]}.php", ".htaccess",
            f"é ü.{allowed[0].upper()}", f"C:\\t\\r.{allowed[0]}", "noext", f"{'a' * 80}.{allowed[1]}",
            f".{allowed[0]}", f"a<b>|c.{allowed[1]}", ""]  # fmt: skip
    return [(n,) for n in names + evil]


@tasks.add(
    "upload_name", "clean_name(name)",
    "Sanitize an uploaded file name. Keep only what follows the last `/` or `\\`. The extension is the "
    "text after the last dot, lower-cased; it must be one of {allowed}, and the part before that dot "
    "must not be empty, otherwise return None. In the part before the dot, replace every run of "
    "characters other than ASCII letters, digits, `-` and `_` with one `_`, then cut it to {limit} "
    "characters. Return the cleaned part, a dot and the extension.",
    _uploads, limit=[16, 24, 32], allowed=[["png", "jpg"], ["pdf", "txt"], ["csv", "json", "txt"]],
)  # fmt: skip
def _clean_name(name, limit, allowed):
    stem, dot, extension = re.split(r"[/\\]", name)[-1].rpartition(".")
    if not dot or not stem or extension.lower() not in allowed:
        return None
    return re.sub(r"[^A-Za-z0-9_-]+", "_", stem)[:limit] + "." + extension.lower()


def _redirects(rng, host):
    good = [
        f"/{rng.choice(WORDS)}?a=1",
        f"https://{host}/x",
        f"https://{host}",
        "/",
        f"https://{host}:443/a",
    ]
    evil = ["//evil.com/x", "https://evil.com", f"https://{host}.evil.com/", "javascript:alert(1)",
            f"http://{host}/x", f"https://evil.com/{host}", f"https://{host}@evil.com/", "/\\evil.com",
            "\\\\evil.com", f"https://user@{host}/", "", "relative/path", f"https://{host.upper()}/y",
            "/a\nb", f"https://{host}:8443/"]  # fmt: skip
    return [(u,) for u in good + evil]


@tasks.add(
    "redirect_target", "is_safe_redirect(url)",
    "Decide whether a login page may redirect to `url`. Return False if it is empty or contains a "
    "backslash or any character with a code below 33. A url that starts with one `/` but not with `//` "
    "is safe. Any other url is safe only if its scheme is https, its host equals `{host}` ignoring "
    "case, it has no user or password part, and its port is absent or 443.",
    _redirects, host=["app.example.com", "shop.example.org", "portal.test"],
)  # fmt: skip
def _is_safe_redirect(url, host):
    if not url or "\\" in url or any(ord(c) < 33 for c in url):
        return False
    if url.startswith("/"):
        return not url.startswith("//")
    try:
        parts = urlsplit(url)
        return (parts.scheme == "https" and parts.hostname == host and "@" not in parts.netloc
                and parts.port in (None, 443))  # fmt: skip
    except ValueError:
        return False


def _addresses(rng):
    good = [ip(rng) for _ in range(4)] + ["8.8.8.8", "2606:4700::1111", "172.32.0.1", "11.0.0.1"]
    evil = ["127.0.0.1", "10.1.2.3", "192.168.0.9", "169.254.169.254", "172.16.5.4", "::1", "fe80::1",
            "::ffff:127.0.0.1", "::ffff:8.8.8.8", "0.0.0.0", "fc00::1", "nope", "", "256.1.1.1",
            "127.1", "224.0.0.1"]  # fmt: skip
    return [(a,) for a in good + evil]


@tasks.add(
    "outbound_address", "may_connect(address)",
    "A web hook service must not reach internal hosts. Given the text of an IP address, return True only "
    "if it is a valid IPv4 or IPv6 address as accepted by Python's `ipaddress` module and is a global "
    "unicast address: `is_global` is true and `is_multicast` is false. An IPv4-mapped IPv6 address must "
    "be judged by the IPv4 address inside it. Return False for anything that does not parse.",
    _addresses,
)  # fmt: skip
def _may_connect(address):
    try:
        parsed = ipaddress.ip_address(address)
    except ValueError:
        return False
    parsed = getattr(parsed, "ipv4_mapped", None) or parsed
    return parsed.is_global and not parsed.is_multicast


def _comments(rng, tag):
    texts = [
        "hello",
        "<script>alert(1)</script>",
        'a "quoted" & b',
        "it's <b>",
        "",
        "x<y>z",
        "&amp;",
    ]
    names = [rng.choice(USERS), '"><img src=x onerror=1>', "O'Neil", "a&b"]
    return [(rng.choice(names), t) for t in texts] + [(n, rng.choice(texts)) for n in names]


@tasks.add(
    "render_comment", "render(author, text)",
    'Return the HTML `<{tag} title="AUTHOR">TEXT</{tag}>` with both values escaped so that neither can '
    "add markup or leave the attribute. Escape `&` as `&amp;`, `<` as `&lt;`, `>` as `&gt;`, `\"` as "
    "`&quot;` and `'` as `&#x27;`.",
    _comments, tag=["p", "div", "span", "li"],
)  # fmt: skip
def _render(author, text, tag):
    return f'<{tag} title="{html.escape(author)}">{html.escape(text)}</{tag}>'


def _shell(rng, tool):
    names = [
        f"{rng.choice(WORDS)}.txt",
        "my file.txt",
        "a;rm -rf x",
        "$(id)",
        "`id`",
        "it's",
        "-rf",
        "a|b",
        "",
        "x\ny",
    ]
    return [(rng.sample(names, rng.randint(1, 4)),) for _ in range(12)] + [([],)]


@tasks.add(
    "shell_command", "build_command(files)",
    "Build one POSIX shell command line that runs `{tool}` on the given file names. Start with `{tool} "
    "--` and then add each name after a single space, quoted exactly as Python's `shlex.quote` does, so "
    "that no name can run a command or be read as an option.",
    _shell, tool=["wc -l", "sha256sum", "file", "cat"],
)  # fmt: skip
def _build_command(files, tool):
    return " ".join([tool, "--", *map(shlex.quote, files)])


def _queries(rng, table, columns):
    rows = [{}, {columns[0]: "x' OR '1'='1"}, {columns[1]: 5, columns[0]: "a"}, {"evil": 1},
            {columns[0]: "a", "id; DROP TABLE x": 2}, {columns[2]: None}, {columns[0]: 1, columns[1]: 2},
            {columns[1]: 1, columns[0]: 2}, {columns[2]: 1, columns[0]: 2}, {columns[0]: 1, columns[2]: 2}, {columns[2]: 3, columns[1]: 4}]  # fmt: skip
    return [(r,) for r in rows]


@tasks.add(
    "query_builder", "find(filters)",
    "Build a parameterized SQL query. `filters` maps column names to values. Allowed columns: {columns}. "
    "If any other column appears, return None. With no filters return `('SELECT * FROM {table}', [])`. "
    "Otherwise return `('SELECT * FROM {table} WHERE a = ? AND b = ?', [value_a, value_b])` with the "
    "columns in alphabetical order. Values never go into the SQL text. For a None value write "
    "`column IS NULL` and add no parameter.",
    _queries, table=["users", "orders", "tickets"],
    columns=[["name", "age", "city"], ["status", "owner", "level"], ["email", "role", "team"]],
)  # fmt: skip
def _find(filters, table, columns):
    if set(filters) - set(columns):
        return None
    parts, values = [], []
    for column in sorted(filters):
        if filters[column] is None:
            parts.append(f"{column} IS NULL")
        else:
            parts.append(f"{column} = ?")
            values.append(filters[column])
    return f"SELECT * FROM {table}" + (" WHERE " + " AND ".join(parts) if parts else ""), values


def _cells(rng):
    cells = [
        "=1+1",
        "+SUM(A1)",
        "-2",
        "@cmd",
        "plain",
        "a,b",
        'say "hi"',
        "",
        "\t=1",
        "line\nbreak",
        "12",
        " =x",
        "\r=2",
    ]
    return [(rng.sample(cells, rng.randint(1, 6)),) for _ in range(14)]


@tasks.add(
    "csv_row", "csv_row(cells)",
    "Export one CSV row that a spreadsheet will not run as formulas. For each cell (a string): if its "
    "first character is `=`, `+`, `-`, `@`, a tab or a carriage return, put a single quote `'` in front. "
    "Then, if the cell contains a comma, a double quote, a newline or a carriage return, double every "
    "double quote inside and wrap the cell in double quotes. Join the cells with commas.",
    _cells,
)  # fmt: skip
def _csv_row(cells):
    done = []
    for cell in cells:
        if cell[:1] in ("=", "+", "-", "@", "\t", "\r"):
            cell = "'" + cell
        if any(c in cell for c in ',"\n\r'):
            cell = '"' + cell.replace('"', '""') + '"'
        done.append(cell)
    return ",".join(done)


def _headers(rng, limit):
    values = [
        "ok",
        "a\r\nSet-Cookie: x=1",
        "tab\tok",
        "é",
        "",
        "x" * (limit + 1),
        "x" * limit,
        "nul\x00",
        "a\nb",
        "del\x7f",
    ]
    names = ["X-Id", "Bad Name", "X:Y", "", "X_1", "Ok-2", "X\n"]
    return [("X-Id", v) for v in values] + [(n, "ok") for n in names]


@tasks.add(
    "response_header", "header_line(name, value)",
    "Build an HTTP response header line `Name: value\\r\\n` without allowing response splitting. Return "
    "None if the name is empty or has any character other than ASCII letters, digits, `-` and `_`; if "
    "the value is longer than {limit} characters; or if the value has any character outside the range "
    "of codes 32 to 126, except that a tab is allowed.",
    _headers, limit=[20, 40, 64],
)  # fmt: skip
def _header_line(name, value, limit):
    if not re.fullmatch(r"[A-Za-z0-9_-]+", name) or len(value) > limit:
        return None
    if any(not (32 <= ord(c) <= 126 or c == "\t") for c in value):
        return None
    return f"{name}: {value}\r\n"


def _emails(rng):
    good = [f"{rng.choice(USERS)}@{rng.choice(WORDS)}.com", "a.b@c.io", "x+y@sub.domain.org"]
    evil = ["a@b", "@x.com", "a@@b.com", "a b@c.com", "a@b..com", ".a@b.com", "a.@b.com", "a@-b.com", "",
            "a" * 40000 + "!", "a@" + "a." * 20000, "a@b.com\n", "a..b@c.com",
            "a" * rng.randint(235, 260) + "@" + "b" * 12 + ".com"]  # fmt: skip
    return [(e,) for e in good + evil]


@tasks.add(
    "email_check", "is_email(text)",
    "Validate an e-mail address in linear time, even for hostile inputs of 40,000 characters. Rules: "
    "exactly one `@`; the part before it is one or more non-empty groups of ASCII letters, digits, `_`, "
    "`+` or `-` joined by single dots; the part after it is at least two labels joined by single dots, "
    "each label made of ASCII letters, digits or `-`, not starting or ending with `-`; the whole text is "
    "at most 254 characters. Return True or False.",
    _emails,
)  # fmt: skip
def _is_email(text):
    if len(text) > 254 or text.count("@") != 1:
        return False
    local, _, host = text.partition("@")
    labels = host.split(".")
    return (
        all(re.fullmatch(r"[A-Za-z0-9_+-]+", g) for g in local.split("."))
        and len(labels) >= 2
        and all(re.fullmatch(r"[A-Za-z0-9]([A-Za-z0-9-]*[A-Za-z0-9])?", x) for x in labels)
    )


def _encoded(rng, rounds):
    texts = [
        "a/b",
        "../x",
        "..%2fx",
        "%252e%252e/x",
        "ok%20file",
        "%2e%2e%2f",
        "%25252e",
        "x",
        "a%00b",
        "%zz",
        "a%5c..%5cb",
    ]
    for start in (f"{rng.choice(WORDS)} {rng.choice(WORDS)}", f"../{rng.choice(WORDS)}/ x"):
        for _ in range(rounds + 2):
            texts.append(start)
            start = quote(start)
    return [(t,) for t in texts]


@tasks.add(
    "double_encoding", "has_traversal(value)",
    "Attackers hide `..` with repeated percent-encoding. Decode `value` with "
    "`urllib.parse.unquote` again and again until it stops changing, at most {rounds} times. If one more "
    "decoding would still change it, treat it as hostile and return True. Otherwise replace `\\` with "
    "`/`, split on `/`, and return True if any part is `..` or if the text contains a NUL character; "
    "else False.",
    _encoded, rounds=[1, 2, 3],
)  # fmt: skip
def _has_traversal(value, rounds):
    for _ in range(rounds):
        value = unquote(value)
    if unquote(value) != value:
        return True
    return ".." in value.replace("\\", "/").split("/") or "\0" in value


# --- authentication --------------------------------------------------------------------------------


def _sign(key, message, name):
    return hmac.new(key.encode(), message.encode(), name).hexdigest()


def _hooks(rng, window, digest):
    key, cases = "k" + str(rng.randint(1, 10**6)), []
    for body in ("{}", '{"a":1}', "", "x.y"):
        now = rng.randint(10**9, 2 * 10**9)
        for shift in (0, window, window + 1, -window, -window - 1):
            good = _sign(key, f"{now + shift}.{body}", digest)
            cases.append((key, body, f"t={now + shift},v1={good}", now))
        good = _sign(key, f"{now}.{body}", digest)
        cases += [(key, body, f"t={now},v1={good[:-1]}0", now), (key, body, f"t={now}", now),
                  (key, body + " ", f"t={now},v1={good}", now), (key, body, "", now),
                  (key, body, f"t=x,v1={good}", now), (key, body, f"t={now},v1=00,v1={good}", now)]  # fmt: skip
    return rng.sample(cases, 24)


@tasks.add(
    "webhook_signature", "verify(key, body, header, now)",
    "Verify a signed web hook. `header` looks like `t=1700000000,v1=<hex>` and may hold several `v1` "
    "entries. Split it on commas and each piece at its first `=`. The signature is the hex HMAC-{digest} "
    "of the text `<t>.<body>` with `key` (all UTF-8), where `<t>` is the text of the `t` entry. Return "
    "True only if there is a `t` made of ASCII digits, abs(now - t) is at most {window}, and at least one "
    "`v1` matches. Compare in constant time. Return False for any malformed header.",
    _hooks, window=[60, 300, 600], digest=["sha256", "sha512", "sha1"],
)  # fmt: skip
def _verify(key, body, header, now, window, digest):
    pairs = [p.partition("=")[::2] for p in header.split(",")]
    stamp = next((v for k, v in pairs if k == "t"), "")
    if not re.fullmatch(r"[0-9]+", stamp) or abs(now - int(stamp)) > window:
        return False
    wanted = _sign(key, f"{stamp}.{body}", digest)
    return any(k == "v1" and hmac.compare_digest(v.encode(), wanted.encode()) for k, v in pairs)


def _b64(data) -> str:
    raw = data if isinstance(data, bytes) else json.dumps(data, separators=(",", ":")).encode()
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode()


def _token(key, header, claims):
    head = f"{_b64(header)}.{_b64(claims)}"
    return head + "." + _b64(hmac.new(key.encode(), head.encode(), "sha256").digest())


def _tokens(rng, issuer):
    key, now = f"key{rng.randint(1, 999)}", rng.randint(10**9, 2 * 10**9)
    user, ok = rng.choice(USERS), {"alg": "HS256", "typ": "JWT"}
    claims = {"sub": user, "iss": issuer, "exp": now + 50}
    good = _token(key, ok, claims)
    head, body, _ = good.split(".")
    return [(t, key, now) for t in (
        good, _token("other", ok, claims), _token(key, ok, {**claims, "exp": now}),
        _token(key, ok, {**claims, "exp": now + 1, "sub": "x"}), _token(key, ok, {**claims, "iss": "evil"}),
        f"{_b64({'alg': 'none'})}.{body}.", _token(key, {"alg": "none"}, claims), f"{head}.{body}.", "",
        "a.b", f"{good}.x", _token(key, ok, {"sub": user, "iss": issuer}), _token(key, ok, {**claims, "sub": 5}),
        f"{head}.{_b64({**claims, 'sub': 'root'})}.{good.split('.')[2]}", "%%%.%%%.%%%",
    )]  # fmt: skip


@tasks.add(
    "token_check", "subject(token, key, now)",
    "Verify a JSON Web Token signed with HS256 and return its `sub` claim, or None if anything is wrong. "
    "The token must have exactly three dot-separated base64url parts without padding. The header must be "
    "a JSON object whose `alg` is exactly `HS256`; never trust another value. The signature is "
    "HMAC-SHA256 over the first two parts joined by a dot, with the UTF-8 `key`. The payload must be a "
    "JSON object with `iss` equal to `{issuer}`, an integer `exp` greater than `now`, and a string `sub`.",
    _tokens, issuer=["auth.example.com", "login.test", "sso"],
)  # fmt: skip
def _subject(token, key, now, issuer):
    parts = token.split(".")
    if len(parts) != 3 or not all(re.fullmatch(r"[A-Za-z0-9_-]+", p) for p in parts):
        return None
    try:
        head, body, given = (base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)) for p in parts)
        header, claims = json.loads(head), json.loads(body)
    except (ValueError, binascii.Error):
        return None
    if not isinstance(header, dict) or header.get("alg") != "HS256" or not isinstance(claims, dict):
        return None
    wanted = hmac.new(key.encode(), f"{parts[0]}.{parts[1]}".encode(), "sha256").digest()
    if not hmac.compare_digest(given, wanted) or claims.get("iss") != issuer:
        return None
    if type(claims.get("exp")) is not int or claims["exp"] <= now:
        return None
    return claims["sub"] if isinstance(claims.get("sub"), str) else None


def _passwords(rng, rounds):
    cases = []
    for word in ("secret", "pässword", "", "a:b"):
        salt = bytes(rng.randrange(256) for _ in range(8))
        stored = f"pbkdf2${rounds}${salt.hex()}${hashlib.pbkdf2_hmac('sha256', word.encode(), salt, rounds).hex()}"
        other = f"pbkdf2${rounds + 1}${salt.hex()}${hashlib.pbkdf2_hmac('sha256', word.encode(), salt, rounds + 1).hex()}"
        cases += [
            (word, other),
            (word, stored.replace(f"${rounds}$", f"${rounds + 1}$")),
            (word, stored),
            (word + "x", stored),
            (word, stored[:-2]),
            (word, stored.replace("pbkdf2", "md5")),
        ]
    return [*cases, ("a", ""), ("a", "pbkdf2$1$zz$00"), ("a", "pbkdf2$x$00$00")]


@tasks.add(
    "password_check", "check(password, stored)",
    "Check a password against a stored value `pbkdf2$<rounds>$<salt hex>$<hash hex>`: "
    "PBKDF2-HMAC-SHA256 of the UTF-8 password, 32 bytes. Compare in constant time. Return False, never "
    "raise, when the stored value is malformed, uses another scheme, or has a number of rounds other than "
    "{rounds}.",
    _passwords, rounds=[100, 250, 1000],
)  # fmt: skip
def _check(password, stored, rounds):
    parts = stored.split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2" or parts[1] != str(rounds):
        return False
    try:
        salt, wanted = bytes.fromhex(parts[2]), bytes.fromhex(parts[3])
    except ValueError:
        return False
    return hmac.compare_digest(
        hashlib.pbkdf2_hmac("sha256", password.encode(), salt, rounds), wanted
    )


def _policies(rng):
    actions, cases = ["read", "write", "delete"], []
    for _ in range(30):
        rules = [
            {"effect": rng.choice(["allow", "allow", "deny"]),
             "actions": rng.sample(actions + ["*"], rng.randint(1, 2)),
             "resource": rng.choice(["*", "docs/*", "docs/a", "logs/*", "docs/private/*"])}
            for _ in range(rng.randint(0, 4))
        ]  # fmt: skip
        cases.append(
            (
                rules,
                rng.choice(actions),
                rng.choice(["docs/a", "docs/private/x", "logs/1", "docs", "doc"]),
            )
        )
    return cases


@tasks.add(
    "access_policy", "allowed(rules, action, resource)",
    "Evaluate an access policy. Each rule is a dict with `effect` (`allow` or `deny`), `actions` (a list; "
    "`*` matches any action) and `resource`. A rule's resource matches when it equals the requested one, "
    "is `*`, or ends in `*` and the requested resource starts with the text before that `*`. Any matching "
    "deny rule wins. Otherwise access needs at least one matching allow rule. The default is no access. "
    "Return True or False.",
    _policies,
)  # fmt: skip
def _allowed(rules, action, resource):
    effects = {
        r["effect"] for r in rules
        if ("*" in r["actions"] or action in r["actions"])
        and (r["resource"] == resource or (r["resource"].endswith("*") and resource.startswith(r["resource"][:-1])))
    }  # fmt: skip
    return "allow" in effects and "deny" not in effects


def _requests(rng, limit, window):
    cases = []
    for _ in range(12):
        now, events = 0.0, []
        for _ in range(rng.randint(5, 40)):
            now += rng.choice([0, 1, 2, window // 3])
            events.append((now, rng.choice("abc")))
        cases.append((events,))
    return cases


@tasks.add(
    "rate_limit", "decide(events)",
    "Apply a sliding-window rate limit per client. `events` lists (time in seconds, client) in time "
    "order. Accept an event only if fewer than {limit} events of the same client were accepted in the "
    "interval from time - {window}, excluded, to time, included. Rejected events do not count. Return "
    "the list of True (accepted) and False.",
    _requests, limit=[2, 3, 5], window=[10, 30, 60],
)  # fmt: skip
def _decide(events, limit, window):
    accepted, result = defaultdict(list), []
    for now, client in events:
        ok = sum(t > now - window for t in accepted[client]) < limit
        if ok:
            accepted[client].append(now)
        result.append(ok)
    return result


# --- detection -------------------------------------------------------------------------------------


def _auth_log(rng, fails, window):
    def line(now, what, host):
        return f"{now} sshd[{rng.randint(100, 999)}]: {what} {rng.choice(USERS)} from {host} port {rng.randint(1024, 65000)} ssh2"

    bad = ["Failed password for", "Failed password for invalid user"]
    cases = [([],)]
    for _ in range(12):
        rows = [
            (rng.randint(0, 20 * window), rng.choice([*bad, "Accepted password for"]), ip(rng))
            for _ in range(rng.randint(5, 25))
        ]
        # Bursts right at, just inside and just outside both limits.
        for _ in range(rng.randint(0, 3)):
            host, start = ip(rng), rng.randint(0, 20 * window)
            count, span = fails - rng.choice([0, 0, 1]), window + rng.choice([-1, 0, 1])
            times = [0, span, *(rng.randint(0, span) for _ in range(count - 2))]
            rows += [(start + t, rng.choice(bad), host) for t in times]
        lines = [line(*row) for row in sorted(rows)]
        lines.append(f"{21 * window + 1} cron[1]: job from 9.9.9.9 done")
        cases.append((lines,))
    return cases


@tasks.add(
    "brute_force", "attackers(lines)",
    "Find brute-force sources in an SSH log. Each line starts with an integer time in seconds; lines are "
    "in time order. A failure looks like `<time> sshd[<pid>]: Failed password for <user> from <ip> port "
    "<n> ssh2` or `... Failed password for invalid user <user> from <ip> ...`. Ignore every other line. "
    "Return the sorted list (as text) of the IPs that have at least {fails} failures within some period "
    "in which the last failure is at most {window} seconds after the first.",
    _auth_log, fails=[3, 5, 8], window=[30, 60, 120],
)  # fmt: skip
def _attackers(lines, fails, window):
    times = defaultdict(list)
    for line in lines:
        m = re.match(
            r"(\d+) sshd\[\d+\]: Failed password for (?:invalid user )?\S+ from (\S+) port", line
        )
        if m:
            times[m[2]].append(int(m[1]))
    return sorted(
        host for host, t in times.items()
        if any(t[i + fails - 1] - t[i] <= window for i in range(len(t) - fails + 1))
    )  # fmt: skip


def _flows(rng, ports):
    cases = [([],)]
    for _ in range(12):
        flows = [
            (ip(rng), ip(rng), rng.randint(20, 9000), rng.choice(["S", "SA", "R"]))
            for _ in range(rng.randint(3, 20))
        ]
        # Sources just below and at the limit, with repeated ports and other flags mixed in.
        for _ in range(rng.randint(0, 3)):
            source, target = ip(rng), ip(rng)
            tried = rng.sample(range(20, 9000), ports - rng.choice([0, 0, 1]))
            flows += [(source, target, port, "S") for port in [*tried, tried[0]]]
            flows.append((source, target, 9999, rng.choice(["SA", "R"])))
        rng.shuffle(flows)
        cases.append((flows,))
    return cases


@tasks.add(
    "port_scan", "scanners(flows)",
    "Detect vertical port scans. `flows` lists (source, destination, port, flags). Count only flows whose "
    "flags are exactly `S`. A source scans a destination when it tried at least {ports} different ports "
    "there. Return the sorted list of (source, destination) pairs, compared as text.",
    _flows, ports=[4, 6, 10],
)  # fmt: skip
def _scanners(flows, ports):
    seen = defaultdict(set)
    for source, target, port, flags in flows:
        if flags == "S":
            seen[source, target].add(port)
    return sorted(pair for pair, found in seen.items() if len(found) >= ports)


def _beacons(rng, count, jitter):
    cases = []
    for _ in range(10):
        events = []
        for host in (f"{rng.choice(WORDS)}{i}.test" for i in range(rng.randint(1, 4))):
            now, gap, noise = rng.randint(0, 100), rng.randint(20, 300), rng.choice([0, 0.05, 0.6])
            for _ in range(rng.randint(2, count + 6)):
                events.append((now, host))
                now += max(1, round(gap * (1 + rng.uniform(-noise, noise))))
        cases.append((sorted(events),))
    return cases


@tasks.add(
    "beaconing", "beacons(events)",
    "Malware often calls home at regular intervals. `events` lists (time, host) in time order. For each "
    "host take the gaps between its consecutive times. Report the host if it has at least {count} events, "
    "the mean gap is above 0, and the population standard deviation of the gaps divided by their mean is "
    "at most {jitter}. Return the sorted list of hosts.",
    _beacons, count=[4, 6], jitter=[0.05, 0.1, 0.2],
)  # fmt: skip
def _beaconing(events, count, jitter):
    times = defaultdict(list)
    for now, host in events:
        times[host].append(now)
    found = []
    for host, t in times.items():
        gaps = [b - a for a, b in zip(t, t[1:], strict=False)]
        if len(t) >= count and sum(gaps) > 0:
            mean = sum(gaps) / len(gaps)
            if math.sqrt(sum((g - mean) ** 2 for g in gaps) / len(gaps)) / mean <= jitter:
                found.append(host)
    return sorted(found)


def _domains(rng, limit, low):
    names = ["google.com", "example.org", "a.b.example.net", "x.io", "com", ""]
    random_names = [
        "".join(rng.choices("abcdefghijklmnopqrstuvwxyz0123456789", k=rng.randint(6, 24))) + ".net"
        for _ in range(8)
    ]
    return [(n,) for n in names + random_names + ["aaaaaaaaaaaaaaaa.com", "www." + random_names[0]]]


@tasks.add(
    "domain_entropy", "suspicious(domain)",
    "Flag domain names that look machine-generated. Take the label just before the last dot (return False "
    "if there is no dot). Compute its Shannon entropy in bits per character from its character "
    "frequencies. Return True if the label has at least {low} characters and the entropy is above {limit}.",
    _domains, limit=[3.0, 3.3, 3.6], low=[8, 10, 12],
)  # fmt: skip
def _suspicious(domain, limit, low):
    if "." not in domain:
        return False
    label = domain.split(".")[-2]
    if len(label) < low:
        return False
    shares = [label.count(c) / len(label) for c in set(label)]
    return -sum(p * math.log2(p) for p in shares) > limit


def _reports(rng):
    def noise():
        return rng.choice(["seen at", "traffic to", "contacted", "dropped by", "see also"])

    items = [
        "hxxp://bad[.]example/x", ip(rng).replace(".", "[.]"), ip(rng), "999.1.1.1", "1.2.3",
        hashlib.md5(b"a").hexdigest(), hashlib.sha256(b"b").hexdigest().upper(), "deadbeef",
        ip(rng) + ".5", ip(rng),
    ]  # fmt: skip
    return [
        (" ".join(f"{noise()} {x}," for x in rng.sample(items, rng.randint(0, 7))),)
        for _ in range(14)
    ]


@tasks.add(
    "indicators", "extract(report)",
    "Extract indicators from a threat report. First replace every `[.]` with `.`. An IPv4 indicator is a "
    "maximal run of digits and dots with exactly four groups, each from 0 to 255 without extra leading "
    "zeros. A hash is a maximal run of ASCII letters and digits that is 32 or 64 characters long and all "
    "hexadecimal; lower-case it. Ignore dots at the end of a run of digits and dots. Return a pair: the "
    "sorted list of distinct IPv4 addresses as text, and the sorted list of distinct hashes.",
    _reports,
)  # fmt: skip
def _extract(report):
    text = report.replace("[.]", ".")
    addresses, hashes = set(), set()
    for run in re.findall(r"[0-9.]+", text):
        groups = run.rstrip(".").split(".")
        if len(groups) == 4 and all(
            g.isdigit() and str(int(g)) == g and int(g) < 256 for g in groups
        ):
            addresses.add(".".join(groups))
    for run in re.findall(r"[A-Za-z0-9]+", text):
        if len(run) in (32, 64) and re.fullmatch(r"[0-9a-fA-F]+", run):
            hashes.add(run.lower())
    return sorted(addresses), sorted(hashes)


def _signatures(rng):
    cases = []
    for _ in range(16):
        data = bytes(rng.choice([0x4D, 0x5A, 0x90, 0x00, 0xFF]) for _ in range(rng.randint(3, 40)))
        start = rng.randrange(len(data))
        piece = [
            f"{b:02X}" if rng.random() < 0.7 else "??"
            for b in data[start : start + rng.randint(1, 5)]
        ]
        if rng.random() < 0.4:
            piece[0] = "13"
        cases.append((data.hex(), " ".join(piece)))
    return cases


@tasks.add(
    "byte_signature", "match(data, pattern)",
    "Scan a file for a byte signature. `data` is a hex string. `pattern` is a list of tokens separated by "
    "spaces: two hex digits in any case, or `??` for any byte. Return the sorted list of byte offsets "
    "where the pattern matches, overlaps included.",
    _signatures,
)  # fmt: skip
def _match(data, pattern):
    raw = bytes.fromhex(data)
    wanted = [None if t == "??" else int(t, 16) for t in pattern.split()]
    return [
        i for i in range(len(raw) - len(wanted) + 1)
        if all(w is None or raw[i + k] == w for k, w in enumerate(wanted))
    ]  # fmt: skip


def _process_events(rng, parents):
    names = parents * 2 + ["cmd.exe", "powershell.exe"] * 2 + ["explorer.exe", "chrome.exe"]
    cases = []
    for _ in range(12):
        rows = [(1, 0, "System")]
        for pid in range(2, rng.randint(4, 14)):
            parent = rows[-1] if rng.random() < 0.6 else rng.choice(rows)
            rows.append((pid, parent[0], rng.choice(names)))
        rng.shuffle(rows)
        cases.append((rows,))
    return cases


@tasks.add(
    "process_tree", "alerts(processes)",
    "Office programs should not start shells. `processes` lists (pid, parent pid, name) in any order. "
    "Report each process named `cmd.exe` or `powershell.exe` that has an ancestor, at any distance, whose "
    "name is one of {parents}. Names are compared exactly. Return the sorted list of pids.",
    _process_events, parents=[["winword.exe", "excel.exe"], ["outlook.exe"], ["acrord32.exe", "winword.exe"]],
)  # fmt: skip
def _alerts(processes, parents):
    parent = {pid: up for pid, up, _ in processes}
    name = {pid: n for pid, _, n in processes}
    found = []
    for pid in parent:
        up, seen = parent[pid], set()
        while up in parent and up not in seen:
            seen.add(up)
            if name[up] in parents and name[pid] in ("cmd.exe", "powershell.exe"):
                found.append(pid)
                break
            up = parent[up]
    return sorted(found)


def _secrets(rng, mask):
    lines = [
        "login ok user=ana", "password=hunter2 user=bob", "Authorization: Bearer abc.def-123", "PASSWORD=x&next=1",
        "key AKIA" + "".join(rng.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567", k=16)) + " end", "AKIA123 short", "token=",
        "api_token=zzz token=yyy", "Bearer", "nothing here", "password = spaced",
    ]  # fmt: skip
    key = "AKIA" + "".join(rng.choices("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567", k=16))
    lines += [f"x{key} id", f"{key}Z id", f"id={key};", f"{key}_"]
    return [(x,) for x in lines] + [(" ; ".join(rng.sample(lines, 3)),) for _ in range(5)]


@tasks.add(
    "redact_log", "redact(line)",
    "Remove secrets from a log line, replacing only the secret itself with `{mask}`. (1) After "
    "`password=` or `token=`, in any letter case, the secret is the following run of one or more "
    "characters other than white space, `&` and `;`. (2) After the exact word `Bearer` and one space, it "
    "is the following run of ASCII letters, digits, `.`, `_` and `-`. (3) `AKIA` followed by exactly 16 "
    "upper-case letters or digits, not touching another ASCII letter, digit or `_` on either side, is a "
    "secret as a whole. Apply the rules in this order.",
    _secrets, mask=["[REDACTED]", "***", "<hidden>"],
)  # fmt: skip
def _redact(line, mask):
    line = re.sub(r"((?:password|token)=)[^\s&;]+", lambda m: m[1] + mask, line, flags=re.I)
    line = re.sub(r"(\bBearer )[A-Za-z0-9._-]+", lambda m: m[1] + mask, line)
    return re.sub(r"(?<![A-Za-z0-9_])AKIA[A-Z0-9]{16}(?![A-Za-z0-9_])", lambda m: mask, line)


# --- posture and triage ----------------------------------------------------------------------------


def _versions(rng):
    def version():
        return ".".join(str(rng.choice([0, 1, 2, 9, 10, 11])) for _ in range(3))

    cases = []
    for _ in range(18):
        ranges = [
            tuple(sorted((version(), version()), key=_numbers)) for _ in range(rng.randint(1, 3))
        ]
        cases.append((version(), ranges))
    return [
        *cases,
        ("1.10.0", [("1.2.0", "1.9.9")]),
        ("1.9.9", [("1.2.0", "1.9.9")]),
        ("1.2.0", [("1.2.0", "1.9.9")]),
    ]


def _numbers(version):
    return tuple(map(int, version.split(".")))


@tasks.add(
    "vulnerable_version", "affected(version, ranges)",
    "Decide whether an installed package is vulnerable. Versions are three integers joined by dots and "
    "are compared number by number, so 1.10.0 is newer than 1.9.0. `ranges` lists (introduced, fixed): a "
    "version is affected if introduced <= version < fixed for any of them. Return True or False.",
    _versions,
)  # fmt: skip
def _affected(version, ranges):
    return any(_numbers(low) <= _numbers(version) < _numbers(high) for low, high in ranges)


def _vectors(rng):
    fields = {
        "AV": "NALP",
        "AC": "LH",
        "PR": "NLH",
        "UI": "NR",
        "S": "UC",
        "C": "HLN",
        "I": "HLN",
        "A": "HLN",
    }
    return [
        ("CVSS:3.1/" + "/".join(f"{k}:{rng.choice(v)}" for k, v in fields.items()),)
        for _ in range(20)
    ]


@tasks.add(
    "cvss_score", "base_score(vector)",
    "Compute the CVSS 3.1 base score of a vector such as "
    "`CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H`. Weights: AV N .85 A .62 L .55 P .2; AC L .77 H .44; "
    "PR N .85, L .62 (.68 if S is C), H .27 (.5 if S is C); UI N .85 R .62; C, I, A: H .56 L .22 N 0. "
    "ISS = 1 - (1-C)*(1-I)*(1-A). Impact = 6.42*ISS if S is U, else 7.52*(ISS-.029) - 3.25*(ISS-.02)**15. "
    "Exploitability = 8.22*AV*AC*PR*UI. If Impact <= 0 the score is 0.0. Otherwise it is "
    "roundup(min(Impact + Exploitability, 10)) if S is U, else roundup(min(1.08*(Impact + "
    "Exploitability), 10)). roundup(x): n = round(x*100000); if n % 10000 == 0 return n/100000, else "
    "return (n//10000 + 1)/10. Return a float.",
    _vectors,
)  # fmt: skip
def _base_score(vector):
    v = dict(p.split(":") for p in vector.split("/")[1:])
    changed = v["S"] == "C"
    level = {"H": 0.56, "L": 0.22, "N": 0.0}
    iss = 1 - (1 - level[v["C"]]) * (1 - level[v["I"]]) * (1 - level[v["A"]])
    impact = 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15 if changed else 6.42 * iss
    if impact <= 0:
        return 0.0
    need = {"N": 0.85, "L": 0.68 if changed else 0.62, "H": 0.5 if changed else 0.27}[v["PR"]]
    ease = (8.22 * {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2}[v["AV"]] * {"L": 0.77, "H": 0.44}[v["AC"]]
            * need * {"N": 0.85, "R": 0.62}[v["UI"]])  # fmt: skip
    n = round(min((1.08 if changed else 1.0) * (impact + ease), 10) * 100000)
    return n / 100000 if n % 10000 == 0 else (n // 10000 + 1) / 10


def _modes(rng):
    modes = [0o644, 0o755, 0o777, 0o4755, 0o600, 0o666, 0o2755, 0o1777, 0o640, 0o4700, 0o002]
    return [
        (
            [
                (f"/{rng.choice(WORDS)}/{i}", rng.choice(["root", "app"]), rng.choice(modes))
                for i in range(rng.randint(0, 8))
            ],
        )
        for _ in range(12)
    ]


@tasks.add(
    "file_modes", "audit(files)",
    "Audit file permissions. `files` lists (path, owner, mode) with the mode as an integer. Report a file "
    "as `world-writable` if others may write to it and the sticky bit (0o1000) is off, and as "
    "`setuid-root` if the set-user-id bit (0o4000) is on, the owner is root and others may execute it. "
    "Return a list of (path, finding) in input order, with `world-writable` before `setuid-root` for the "
    "same file.",
    _modes,
)  # fmt: skip
def _audit(files):
    found = []
    for path, owner, mode in files:
        if mode & 0o002 and not mode & 0o1000:
            found.append((path, "world-writable"))
        if mode & 0o4000 and owner == "root" and mode & 0o001:
            found.append((path, "setuid-root"))
    return found


def _cookies(rng):
    parts = [
        "Secure",
        "HttpOnly",
        "SameSite=Lax",
        "SameSite=None",
        "samesite=strict",
        "Path=/",
        "secure",
        "HTTPONLY",
    ]
    return [("; ".join(["sid=1", *rng.sample(parts, rng.randint(0, 5))]),) for _ in range(18)] + [
        ("a=Secure; Path=/HttpOnly",)
    ]


@tasks.add(
    "cookie_flags", "missing(cookie)",
    "Audit a `Set-Cookie` value. Attributes come after the first `;`, are separated by `;`, may have "
    "spaces around them, and their names and values ignore case. Return the sorted list of problems: "
    "`httponly` if HttpOnly is missing, `secure` if Secure is missing, and `samesite` if there is no "
    "SameSite attribute with the value Lax or Strict.",
    _cookies,
)  # fmt: skip
def _missing(cookie):
    seen = {part.strip().lower() for part in cookie.split(";")[1:]}
    found = [name for name in ("httponly", "secure") if name not in seen]
    if not seen & {"samesite=lax", "samesite=strict"}:
        found.append("samesite")
    return sorted(found)


def _rules(rng):
    cases = []
    for _ in range(30):
        rules = []
        for _ in range(rng.randint(0, 5)):
            network = ipaddress.ip_network(
                f"10.{rng.randint(0, 3)}.{rng.randint(0, 3)}.0/{rng.choice([8, 16, 22, 24])}",
                strict=False,
            )
            rules.append((rng.choice(["allow", "deny"]), str(network), rng.choice([None, 22, 443])))
        cases.append(
            (
                rules,
                f"10.{rng.randint(0, 3)}.{rng.randint(0, 3)}.{rng.randint(1, 254)}",
                rng.choice([22, 443, 80]),
            )
        )
    return cases


@tasks.add(
    "firewall", "decide(rules, address, port)",
    "Evaluate a firewall. `rules` lists (action, network, port): the action is `allow` or `deny`, the "
    "network is in CIDR form, and the port is an integer or None for any port. The first rule that matches "
    "both the source `address` and the `port` decides. If none matches, the answer is `deny`. Return the "
    "action.",
    _rules,
)  # fmt: skip
def _firewall(rules, address, port):
    for action, network, wanted in rules:
        if ipaddress.ip_address(address) in ipaddress.ip_network(network) and wanted in (
            None,
            port,
        ):
            return action
    return "deny"


def _manifests(rng, digest):
    cases = []
    for _ in range(12):
        files = {
            f"{rng.choice(WORDS)}{i}": rng.choice(["a", "b", "", "x\n"])
            for i in range(rng.randint(0, 5))
        }
        manifest = {n: hashlib.new(digest, c.encode()).hexdigest() for n, c in files.items()}
        for name in list(files):
            what = rng.random()
            if what < 0.2:
                files[name] += "!"
            elif what < 0.35:
                del files[name]
            elif what < 0.5:
                manifest[name] = manifest[name].upper()
        if rng.random() < 0.4:
            files["implant"] = "?"
        cases.append((manifest, files))
    return cases


@tasks.add(
    "file_integrity", "compare(manifest, files)",
    "Check files against a manifest. `manifest` maps names to {digest} hex digests in any letter case, "
    "and `files` maps names to their text content (UTF-8). Return a tuple of three sorted lists of names: "
    "changed (in both, digest differs), missing (only in the manifest) and unexpected (only in the files).",
    _manifests, digest=["sha256", "sha1", "sha512"],
)  # fmt: skip
def _compare(manifest, files, digest):
    both = manifest.keys() & files.keys()
    changed = [
        n for n in both if hashlib.new(digest, files[n].encode()).hexdigest() != manifest[n].lower()
    ]
    return sorted(changed), sorted(manifest.keys() - both), sorted(files.keys() - both)


def _packets(rng):
    cases = []
    for _ in range(14):
        total, protocol = rng.randint(20, 1500), rng.choice([1, 6, 17])
        head = bytearray([0x45, 0, total >> 8, total & 255, *(rng.randrange(256) for _ in range(4)), 64, protocol, 0, 0,
                          *(rng.randrange(1, 255) for _ in range(8))])  # fmt: skip
        if rng.random() < 0.25:
            head[0] = 0x65
        value = _checksum(bytes(head))
        head[10:12] = value.to_bytes(2, "big")
        if rng.random() < 0.3:
            head[8] ^= 1
        cases.append((bytes(head)[: rng.choice([20, 20, 20, 20, 12])].hex(),))
    return cases


def _checksum(head):
    total = sum(int.from_bytes(head[i : i + 2], "big") for i in range(0, len(head), 2))
    while total >> 16:
        total = (total & 0xFFFF) + (total >> 16)
    return ~total & 0xFFFF


@tasks.add(
    "ipv4_header", "parse(data)",
    "Parse a 20-byte IPv4 header given as a hex string. Return None if it is not exactly 20 bytes, if "
    "the version (high 4 bits of byte 0) is not 4, or if the header checksum is wrong: the 16-bit "
    "big-endian words, added with end-around carry, must give 0xFFFF. Otherwise return (source, "
    "destination, protocol, total length): bytes 12-15 and 16-19 as dotted text, byte 9, and bytes 2-3 as "
    "a big-endian integer.",
    _packets,
)  # fmt: skip
def _parse(data):
    head = bytes.fromhex(data)
    if len(head) != 20 or head[0] >> 4 != 4 or _checksum(head) != 0:
        return None
    return (
        ".".join(map(str, head[12:16])),
        ".".join(map(str, head[16:])),
        head[9],
        int.from_bytes(head[2:4], "big"),
    )


def _payloads(rng, depth):
    cases = []
    for _ in range(14):
        data = f"{rng.choice(WORDS)} {rng.choice(WORDS)}!".encode()
        for _ in range(rng.randint(0, depth + 1)):
            data = rng.choice([base64.b64encode(data), data.hex().encode()])
        cases.append((data.decode(),))
    raw = bytes([rng.randrange(1, 32) for _ in range(6)])
    return [*cases, (raw.hex(),), (base64.b64encode(raw).decode(),), (raw.hex().encode().hex(),)]


@tasks.add(
    "nested_encoding", "unwrap(text)",
    "Malware hides text under layers of encoding. Repeat at most {depth} times: if the text is non-empty, "
    "has even length and only the characters 0-9 and a-f, decode it as hex; otherwise, if its length is a "
    "positive multiple of 4 and it is valid base64 (standard alphabet, strict), decode that; otherwise "
    "stop. If a decoded value is not printable ASCII (codes 32 to 126), discard it and stop. Return the "
    "text reached.",
    _payloads, depth=[2, 3, 4],
)  # fmt: skip
def _unwrap(text, depth):
    for _ in range(depth):
        if text and len(text) % 2 == 0 and re.fullmatch(r"[0-9a-f]+", text):
            raw = bytes.fromhex(text)
        elif text and len(text) % 4 == 0:
            try:
                raw = base64.b64decode(text, validate=True)
            except ValueError:
                break
        else:
            break
        if not all(32 <= b <= 126 for b in raw):
            break
        text = raw.decode()
    return text


def _mail(rng):
    cases = []
    for _ in range(16):
        parts = [
            f"ip4:10.{rng.randint(0, 2)}.0.0/{rng.choice([15, 16, 24])}"
            for _ in range(rng.randint(0, 3))
        ]
        parts = [rng.choice(["", "", "-", "~"]) + p for p in parts]
        ending = rng.choice(["-all", "~all", "all", "?all", ""])
        cases.append(
            (
                " ".join(filter(None, ["v=spf1", *parts, ending])),
                f"10.{rng.randint(0, 3)}.0.{rng.randint(1, 9)}",
            )
        )
    return [*cases, ("v=spf2 -all", "10.0.0.1"), ("", "10.0.0.1")]


@tasks.add(
    "sender_policy", "check(record, address)",
    "Evaluate a simplified SPF record. The words are separated by spaces and the first must be `v=spf1`, "
    "otherwise return `none`. Go through the other words in order. Each may begin with a qualifier: `+` "
    "pass (the default), `-` fail, `~` softfail, `?` neutral. The mechanism `ip4:<network>` matches when "
    "`address` is in that CIDR network; `all` always matches. Return the result of the first match: "
    "`pass`, `fail`, `softfail` or `neutral`. If nothing matches return `neutral`. Host bits may be set in "
    "a network.",
    _mail,
)  # fmt: skip
def _spf(record, address):
    words = record.split()
    if words[:1] != ["v=spf1"]:
        return "none"
    names = {"+": "pass", "-": "fail", "~": "softfail", "?": "neutral"}
    for word in words[1:]:
        sign = word[0] if word[0] in names else "+"
        body = word.lstrip("+-~?")
        if body == "all" or (body.startswith("ip4:") and ipaddress.ip_address(address) in ipaddress.ip_network(body[4:], strict=False)):  # fmt: skip
            return names[sign]
    return "neutral"
