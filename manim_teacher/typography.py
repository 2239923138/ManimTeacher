"""Typography for Manim labels."""
import re

LATIN_FONT = "Times New Roman"
LATIN = re.compile(r"[!-~]+(?: +[!-~]+)*")


def text_options(text):
    if LATIN.fullmatch(text):
        return {"font": LATIN_FONT}
    spans = {f"[{m.start()}:{m.end()}]": LATIN_FONT for m in LATIN.finditer(text)}
    return {"font": "SimSun", **({"t2f": spans} if spans else {})}
