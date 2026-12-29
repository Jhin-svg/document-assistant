"""Turn a contract PDF into clauses, each with its page number.

A PDF stores where letters sit on the page, not words and sentences. pdftotext
(from Poppler) puts them back in reading order. Two things still need fixing:

- Some Arabic words come back in two pieces, because the font leaves a tiny gap
  inside them. A real space is wider, so we can tell them apart.
- The bilingual lease has two columns. We read each half of the page by itself.
"""

import html
import re
import subprocess
import unicodedata

# Vowel marks and the stretching letter, then invisible direction marks. Readers write
# Arabic without them, so removing them lets a question and a clause match.
MARKS = re.compile("[\u064b-\u0652\u0640\u200e\u200f]")
DIRECTIONS = re.compile("[\u202a-\u202e\u2066-\u2069]")
WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')

# "Clause 6: Payment terms" or its Arabic form. The colon can land on either side
# of the number, because Arabic runs right to left and numbers left to right.
HEADING = re.compile(r"^:?\s*(?:Clause|المادة)\s*(?::\s*(\d+)|(\d+)\s*:)\s*(.+)$")
JOIN = "\x00"  # never appears in a PDF's text
FOOTER = re.compile(r"SAMPLE - FAKE|بيانات وهمية")


def pdftotext(path, page, half, *options):
    """Run pdftotext on one page, or on its left (0) or right (1) half."""
    command = ["pdftotext", "-f", str(page), "-l", str(page), *options]
    if half is not None:
        command += ["-x", str(298 * half), "-y", "0", "-W", "298", "-H", "842"]  # A4 in points
    return subprocess.run([*command, str(path), "-"], check=True,
                          capture_output=True, text=True).stdout


def clean(text):
    # Inside right-to-left text, pdftotext writes "51، " as <mark>" ،51"<mark>, in the order
    # you see on the page. The space and comma belong after the number, so move them there.
    text = MARKS.sub("", text)
    text = re.sub("\u202a([ ،.(]+)([^\u202a-\u202e]*)\u202c",
                  lambda match: match[2] + match[1][::-1], text)
    return re.sub(r"[ \t]+", " ", DIRECTIONS.sub("", unicodedata.normalize("NFKC", text)))


def split_words(path, page, half):
    """Find pairs of Arabic pieces whose gap is too narrow to be a space."""
    pairs = set()
    boxes = pdftotext(path, page, half, "-bbox-layout")
    for line in re.findall(r"<line.*?</line>", boxes, re.S):
        words = [(float(a), float(b), float(c), float(d), html.unescape(w))
                 for a, b, c, d, w in WORD.findall(line)]
        for left, right in zip(words, words[1:]):
            gap = right[0] - left[2]
            height = right[3] - right[1]
            # Gaps inside a word measure up to 0.12 of the height, and real spaces 0.15. The mark
            # in "جزءًا" only comes at the end of a word, so nothing is joined after it.
            if gap < 0.135 * height and "\u064b" not in right[4]:
                # This output lists letters from left to right, so Arabic is backwards.
                pairs.add((clean(right[4][::-1]).strip(), clean(left[4][::-1]).strip()))
    # The letter ة only ever ends a word, so nothing can be joined after it.
    return {(a, b) for a, b in pairs if re.search("[\u0621-\u0628\u062a-\u064a]$", a)
            and re.match("[\u0621-\u064a]", b)}


def read_page(path, page, half=None):
    text = clean(pdftotext(path, page, half))
    for first, second in split_words(path, page, half):
        # JOIN marks where a gap was closed, so a word in three pieces is joined twice.
        text = re.sub(rf"(?<![^\s{JOIN}]){re.escape(first)} {re.escape(second)}",
                      first + JOIN + second, text)
    lines = [line.strip() for line in text.replace(JOIN, "").splitlines()]
    return [line for line in lines if line and not FOOTER.search(line)]


def read_clauses(path, language):
    """Return a list of {number, heading, page, language, text}."""
    info = subprocess.run(["pdfinfo", str(path)], check=True, capture_output=True, text=True).stdout
    pages = int(re.search(r"Pages:\s+(\d+)", info).group(1))
    columns = [("en", 0), ("ar", 1)] if language == "bi" else [(language, None)]
    clauses = []
    for column_language, half in columns:
        current = None
        for page in range(1, pages + 1):
            for line in read_page(path, page, half):
                match = HEADING.match(line)
                number = int(match.group(1) or match.group(2)) if match else None
                # Only the next number starts a clause. Any other is a reference to one.
                if number == (current["number"] + 1 if current else 1):
                    current = {"number": number, "heading": match.group(3), "page": page,
                               "language": column_language, "text": ""}
                    clauses.append(current)
                elif current:  # text before clause 1 is only the title
                    current["text"] = (current["text"] + " " + line).strip()
    return clauses
