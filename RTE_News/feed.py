# Feed parsing and text helpers. No badge APIs here, so it also runs on a PC.

ENTITIES = (("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&apos;", "'"),
            ("&nbsp;", " "), ("&amp;", "&"))

# Things the pixel font can't draw. Square brackets are markup to screen.text()
SWAPS = {0x2013: "-", 0x2014: "-", 0x2212: "-", 0xa0: " ", 0x2009: " ",
         0x202f: " ", 0x5b: "(", 0x5d: ")"}
EXTRAS = (0x2018, 0x2019, 0x201a, 0x201c, 0x201d, 0x201e, 0x2022, 0x2026, 0x20ac)

MONTHS = ("Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")


def _numeric_entities(s):
    out = ""
    while True:
        a = s.find("&#")
        b = s.find(";", a)
        if a < 0 or b < 0:
            return out + s
        code = s[a + 2:b]
        try:
            ch = chr(int(code[1:], 16) if code[:1] in ("x", "X") else int(code))
        except ValueError:
            ch = "&#" + code + ";"
        out += s[:a] + ch
        s = s[b + 1:]


def clean(raw):
    s = raw.decode("utf-8").strip()
    if s.startswith("<![CDATA["):
        s = s[9:-3]
    s = _numeric_entities(s)
    for name, ch in ENTITIES:
        s = s.replace(name, ch)
    out = ""
    for ch in s:
        c = ord(ch)
        if c in SWAPS:
            out += SWAPS[c]
        elif c in (9, 10, 13):
            out += " "
        elif 32 <= c < 127 or 0xa1 <= c < 0x180 or c in EXTRAS:
            out += ch
        # anything else (word joiners and so on) is dropped
    return " ".join(out.split())


def read_titles(stream, limit, block=1024):
    # Reads only as much of the feed as it needs, one item in memory at a time
    titles = []
    buf = b""
    while len(titles) < limit:
        data = stream.read(block)
        if not data:
            break
        buf += data
        while len(titles) < limit:
            end = buf.find(b"</item>")
            if end < 0:
                break
            start = buf.find(b"<item>")
            a = buf.find(b"<title>", start)
            b = buf.find(b"</title>", a)
            if 0 <= start < a < b < end:
                title = clean(buf[a + 7:b])
                if title and title not in titles:
                    titles.append(title)
            buf = buf[end + 7:]
    return titles


def wrap(text, width, measure, max_lines):
    lines = []
    line = ""
    for word in text.split(" "):
        test = line + " " + word if line else word
        if not line or measure(test) <= width:
            line = test
        else:
            lines.append(line)
            line = word
    lines.append(line)

    if len(lines) > max_lines:
        lines = lines[:max_lines]
        lines[-1] += "..."
    for i, line in enumerate(lines):
        while measure(line) > width and len(line) > 4:
            line = line[:-4].rstrip() + "..."
        lines[i] = line
    return lines


def _last_sunday(year, month):
    # Day of the last Sunday in March or October (both have 31 days)
    y = year
    m = month
    if m < 3:
        m += 12
        y -= 1
    # Zeller's congruence for the 31st: 0 = Saturday, 1 = Sunday
    dow = (31 + 13 * (m + 1) // 5 + y + y // 4 - y // 100 + y // 400) % 7
    return 31 - (dow - 1) % 7


def irish_time(date):
    # "Fri, 25 Dec 2026 17:16:09 GMT" -> "17:16", allowing for summer time
    try:
        _, day, month, year, clock = date.split(" ")[:5]
        day, month, year = int(day), MONTHS.index(month) + 1, int(year)
        hour, minute = int(clock[:2]), clock[3:5]
    except ValueError:
        return ""
    t = (month, day, hour)
    if (3, _last_sunday(year, 3), 1) <= t < (10, _last_sunday(year, 10), 1):
        hour = (hour + 1) % 24
    return "{:02d}:{}".format(hour, minute)
