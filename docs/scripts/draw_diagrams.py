"""Draw the SVG diagrams in docs/diagrams. No packages needed: python docs/scripts/draw_diagrams.py

Every diagram is 880 units wide, which is about the width of a page on GitHub, so text
shows at its real size. Each has its own light background, so it also reads in dark mode.
"""

from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "diagrams"
WIDTH = 880
INK, SOFT, LINE = "#1f2328", "#59636e", "#6e7781"
# fill, border: the same meaning in every diagram
COLORS = {
    "code": ("#ddf4ff", "#0969da"),
    "model": ("#fbefff", "#8250df"),
    "person": ("#dafbe1", "#1a7f37"),
    "data": ("#fff8c5", "#9a6700"),
    "plain": ("#f6f8fa", "#818b98"),
}
FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"


class Drawing:
    def __init__(self, name, height, title, description):
        self.name, self.height = name, height
        self.parts = [
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" '
            f'width="{WIDTH}" height="{height}" role="img" aria-labelledby="t d" '
            f'font-family="{FONT}">',
            f'<title id="t">{escape(title)}</title><desc id="d">{escape(description)}</desc>',
            '<defs><marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" '
            f'markerHeight="8" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{LINE}"/>'
            "</marker></defs>",
            f'<rect x=".5" y=".5" width="{WIDTH - 1}" height="{height - 1}" rx="10" fill="#ffffff" '
            'stroke="#d1d9e0"/>',
        ]

    def text(self, x, y, words, size=14, color=INK, weight=400, anchor="start", room=None):
        """`room` is the space the words must fit in. Widths are estimates, on the wide side."""
        width = len(words) * size * (0.56 if weight > 400 else 0.52)
        if room and width > room:
            raise ValueError(f"{self.name}: {words!r} needs {width:.0f}, has {room:.0f}")
        self.parts.append(
            f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" fill="{color}" '
            f'text-anchor="{anchor}">{escape(words)}</text>'
        )

    def rect(self, x, y, w, h, kind, dashed=False):
        fill, border = COLORS[kind]
        dash = ' stroke-dasharray="6 4"' if dashed else ""
        self.parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" fill="{fill}" '
            f'stroke="{border}" stroke-width="1.5"{dash}/>'
        )

    def box(self, x, y, w, h, title, lines=(), kind="code", dashed=False):
        """A box with a bold title and smaller lines, centered as one block."""
        self.rect(x, y, w, h, kind, dashed)
        top = y + (h - 16 - 19 * len(lines)) / 2 + 13
        self.text(x + w / 2, top, title, 16, INK, 600, "middle", w - 12)
        for number, line in enumerate(lines, 1):
            self.text(x + w / 2, top + 20 * number, line, 14, SOFT, 400, "middle", w - 12)

    def arrow(self, *points, dashed=False):
        path = " ".join(f"{x},{y}" for x, y in points)
        dash = ' stroke-dasharray="6 4"' if dashed else ""
        self.parts.append(
            f'<polyline points="{path}" fill="none" stroke="{LINE}" stroke-width="1.5" '
            f'marker-end="url(#arrow)"{dash}/>'
        )

    def key(self, y, items):
        x = 40
        for kind, words in items:
            self.rect(x, y - 12, 16, 14, kind)
            self.text(x + 24, y, words, 13, SOFT)
            x += 46 + len(words) * 7

    def save(self):
        OUT.mkdir(exist_ok=True)
        text = "\n".join([*self.parts, "</svg>"]) + "\n"
        (OUT / f"{self.name}.svg").write_text(text, encoding="utf-8", newline="\n")


def architecture():
    d = Drawing(
        "architecture",
        560,
        "One turn of the conversation",
        "The insurer's words are corrected, read by a model or its offline stand-in, and checked by "
        "code. Code saves the value or asks again, then chooses the next question.",
    )
    d.box(40, 30, 240, 92, "Insurer", ["scripted, typed,", "or spoken"], "person")
    d.box(320, 30, 240, 92, "Correct", ["fix phrases that speech", "recognition gets wrong"])
    d.box(600, 30, 240, 92, "Read", ["Gemini, or patterns", "that work offline"], "model")
    d.arrow((280, 76), (318, 76))
    d.arrow((560, 76), (598, 76))
    d.arrow((720, 122), (720, 180))
    d.text(734, 156, "raw value", 14, SOFT)
    d.box(600, 182, 240, 92, "Check", ["right form and range, and", "no clash with other values"])
    d.arrow((600, 228), (562, 228))
    d.box(320, 182, 240, 92, "Decide", ["save, ask again, or", "leave for follow-up"])
    d.arrow((320, 228), (282, 228))
    d.box(40, 182, 240, 92, "Next question", ["always in the same order,", "held in code"])
    d.arrow((160, 182), (160, 124))
    d.text(174, 158, "asks", 14, SOFT)
    d.arrow((440, 274), (440, 332))
    d.box(
        200,
        334,
        480,
        92,
        "Record",
        [
            "17 fields, each with the words it was read from,",
            "and the reason for every field still missing",
        ],
        "data",
    )
    d.text(
        40,
        470,
        "The model sees one question and one answer. It never picks a question or saves a value.",
        15,
        room=800,
    )
    d.key(520, [("person", "person"), ("code", "code"), ("model", "model"), ("data", "saved file")])
    d.save()


def call():
    d = Drawing(
        "call",
        420,
        "The three parts of a call",
        "The agent identifies the patient, asks 17 questions in four groups, and ends with a record. "
        "After three unclear answers it moves on.",
    )
    d.box(
        40,
        30,
        230,
        110,
        "1. Identify",
        ["give the name, birth date,", "and member number,", "only when asked"],
    )
    d.box(325, 30, 230, 110, "2. Ask", ["17 questions", "in four groups"])
    d.box(610, 30, 230, 110, "3. Finish", ["say goodbye and", "write the record"], "data")
    d.arrow((270, 85), (323, 85))
    d.arrow((555, 85), (608, 85))
    d.text(40, 186, "What the agent does with an answer in part 2", 16, INK, 600)
    for number, (heard, does) in enumerate(
        [
            ("A clear value", "Saves it and asks the next question"),
            ("Unclear, or it clashes with a saved value", "Asks again, up to three tries in all"),
            ("“I don't have that”", "Lists the field for follow-up and moves on"),
            ("“Please hold”", "Waits, without using up a try"),
            ("“What was the member number?”", "Answers, then repeats its question"),
        ]
    ):
        y = 218 + 38 * number
        d.text(40, y, heard, 15, room=360)
        d.text(430, y, does, 15, SOFT, room=410)
        if number < 4:
            d.parts.append(f'<path d="M40 {y + 13}H840" stroke="#d1d9e0"/>')
    d.save()


if __name__ == "__main__":
    for draw in (architecture, call):
        draw()
