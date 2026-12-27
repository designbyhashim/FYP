"""Shared visual pieces for GraduPredict. See design/DESIGN.md.

Anything typed by a user is escaped before it is placed in HTML.
"""

from html import escape
from urllib.parse import quote

import streamlit as st

# (name, start %, end %, label)
BANDS = [
    ("High", 0, 45, "High risk, below 45%"),
    ("Medium", 45, 70, "Medium, 45 to 70%"),
    ("Low", 70, 100, "Low risk, 70% or above"),
]


# ==================================================
# ARTWORK
# Streamlit removes <svg> from HTML, so drawings are CSS backgrounds.
# ==================================================

def _x(p):
    """Horizontal position (%) of a probability on the hill."""
    return 4 + p * 84


def _y(p):
    """Vertical position (%) of a probability on the hill."""
    return 80 - 34 * p ** 1.4


def _background(svg):
    return f"url(\"data:image/svg+xml,{quote(svg)}\")"


def _hill():
    line = " L".join(f"{_x(i / 40):.2f} {_y(i / 40):.2f}" for i in range(41))
    marks = "".join(
        f'<path d="M{_x(p):.2f} {_y(p):.2f}V100" stroke="#fff" stroke-opacity=".5" '
        'stroke-width="1.5" stroke-dasharray="4 5" vector-effect="non-scaling-stroke"/>'
        for p in (0.45, 0.70)
    )
    return _background(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" preserveAspectRatio="none">'
        '<path d="M0 70C18 40 30 62 46 50S74 18 100 34V100H0Z" fill="#2F62EA"/>'
        '<path d="M0 84C14 66 34 74 52 62S84 44 100 40V100H0Z" fill="#2556DC"/>'
        f'<path d="M0 {_y(0)}L{line} L100 {_y(1)}V100H0Z" fill="#1738A0"/>{marks}'
        f'<path d="M{line}" fill="none" stroke="#fff" stroke-width="5" stroke-linecap="round" '
        'vector-effect="non-scaling-stroke"/></svg>'
    )


FLAG = _background(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 34 52">'
    '<path d="M3 2v50" stroke="#fff" stroke-width="4" stroke-linecap="round"/>'
    '<path d="M5 4c9-5 16 5 27 0v18c-11 5-18-5-27 0z" fill="#F97316"/></svg>'
)
LOGO = _background(
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 34 34">'
    '<rect width="34" height="34" rx="10" fill="#1D4ED8"/>'
    '<path d="M6 27c9 0 13-5 19-15" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round"/>'
    '<circle cx="25" cy="11" r="4.5" fill="#F97316"/></svg>'
)

CSS = """
<style>
[data-testid="stForm"] [data-testid="InputInstructions"]{display:none}
.gp{--ink:#0F172A;--soft:#475569;--blue:#1D4ED8;--deep:#1738A0;--sky:#E6EEFF;--peach:#FFE8D3;--orange:#F97316;--line:#CBD5E1;--Low:#0B6B5D;--Medium:#A34A05;--High:#B3261E;color:var(--ink);line-height:1.5}
.gp *{box-sizing:border-box;min-width:0}
.gp h1,.gp h2,.gp p,.gp ol{margin:0;padding:0;color:inherit}
.gp h1,.gp h2,.gp-num,.gp-gain{font-family:Outfit,"Work Sans",sans-serif}
.gp h1{font-size:clamp(2rem,4.4vw,3rem);line-height:1.06;font-weight:700;letter-spacing:-.025em;text-wrap:balance;overflow-wrap:anywhere}
.gp h2{font-size:1.4rem;line-height:1.25;font-weight:700;letter-spacing:-.01em}
.gp .gp-lead{color:var(--soft);margin-top:.6rem;max-width:64ch}
.gp .gp-soft{color:var(--soft);font-size:.9rem}
.gp-brand{display:flex;align-items:center;gap:10px;font:700 1.35rem Outfit,sans-serif;letter-spacing:-.02em}
.gp-brand i{width:34px;height:34px;flex:none;background:LOGO}
.gp-steps{display:grid;grid-auto-columns:minmax(0,1fr);grid-auto-flow:column;gap:8px;margin-top:10px}
.gp-steps span{border-top:8px solid var(--sky);border-radius:4px;padding-top:8px;color:var(--soft)}
.gp-steps .done{border-color:var(--blue)}
.gp-steps .now{border-color:var(--orange);color:var(--ink);font-weight:700}
.gp-err{color:var(--High);font-size:.9rem;font-weight:600}
.gp-chip{display:inline-block;color:#fff;border-radius:99px;padding:3px 12px;font-weight:600;font-size:.875rem;white-space:nowrap}
.gp-climb{position:relative;height:clamp(290px,34vw,380px);background:#1D4ED8 HILL 0 0/100% 100% no-repeat;color:#fff;border-radius:24px;overflow:hidden}
.gp-climb.gp-small{height:270px;border-radius:20px}
.gp-climb .gp-chip{position:absolute;left:22px;top:20px;background:#fff}
.gp-band{position:absolute;bottom:10px;font-size:.875rem;line-height:1.25;padding-right:6px}
.gp-flag{position:absolute;width:34px;height:52px;transform:translate(-3px,-100%);background:FLAG}
.gp-pin{position:absolute;width:26px;height:26px;margin:-13px 0 0 -13px;border-radius:50%;background:var(--orange);border:4px solid #fff}
.gp-was{position:absolute;width:20px;height:20px;margin:-10px 0 0 -10px;border-radius:50%;border:3px dashed #fff}
.gp-dot{position:absolute;width:15px;height:15px;margin:-8px 0 0 -8px;border-radius:50%;background:#fff;border:2px solid var(--blue)}
.gp-dot.hot{background:var(--orange)}
.gp-num{position:absolute;font-size:clamp(3.2rem,8vw,5.6rem);line-height:1;font-weight:700;letter-spacing:-.05em;white-space:nowrap}
.gp-small .gp-num{font-size:2.5rem}
.gp-tile{border-radius:24px;padding:clamp(20px,3vw,30px)}
.gp-peach{background:var(--peach)}.gp-sky{background:var(--sky)}
.gp-next{list-style:none;margin-top:14px!important}
.gp-next li{display:flex;flex-wrap:wrap;gap:4px 14px;align-items:baseline;margin:0;padding:12px 0;border-top:1.5px solid #0F172A26}
.gp-next li>span:last-child{flex:1 1 10rem}
.gp-gain{flex:none;width:8.6rem;font-size:2rem;line-height:1;font-weight:700;letter-spacing:-.03em}
.gp-gain small{font:500 .875rem "Work Sans",sans-serif;letter-spacing:0}
.gp-bar{display:flex;gap:3px}
.gp-bar i{height:8px;background:var(--line)}
.gp-bar .on{background:var(--blue)}
.gp-mini{position:relative}
.gp-mini b{position:absolute;top:-4px;width:16px;height:16px;margin-left:-8px;border-radius:50%;background:var(--orange);border:3px solid #fff}
.gp-row{display:grid;grid-template-columns:minmax(0,10rem) 4.5rem minmax(0,1fr) 8rem;gap:16px;align-items:center;padding:13px 0;border-bottom:1px solid var(--line)}
.gp-row>span:first-child{overflow-wrap:anywhere}
.gp-f{display:grid;grid-template-columns:minmax(0,9.5rem) minmax(0,1fr);gap:12px;align-items:center;padding:6px 0;line-height:1.25}
.gp-f div{position:relative;height:20px;background:linear-gradient(var(--ink),var(--ink)) 50%/1.5px 100% no-repeat}
.gp-f i{position:absolute;top:0;bottom:0;border-radius:4px}
.gp-m{margin-top:16px}.gp-m>div:first-child{display:flex;justify-content:space-between;gap:10px}
.gp-track{background:#fff;height:14px;border-radius:7px;margin:5px 0;overflow:hidden}
.gp-track i{display:block;height:100%;background:var(--blue)}
.gp .gp-note{margin-top:18px;font-weight:600}
@keyframes gp-pop{from{opacity:0;transform:scale(.2)}to{opacity:1;transform:none}}
@keyframes gp-in{from{opacity:0}to{opacity:1}}
.gp-play .gp-pin{animation:gp-pop .35s .2s ease-out backwards}
.gp-play .gp-num{animation:gp-in .3s .4s ease-out backwards}
@media(prefers-reduced-motion:reduce){.gp-play *{animation:none!important}}
@media(max-width:640px){.st-key-example{display:none}.gp-row{grid-template-columns:minmax(0,1fr) auto auto;gap:8px 12px}.gp-row .gp-mini{grid-column:1/-1;order:5}.gp-band{font-size:.8rem}}
</style>
""".replace("HILL", _hill()).replace("FLAG", FLAG).replace("LOGO", LOGO)

def load_styles():
    st.html(CSS)


def html(body):
    st.html(f'<div class="gp">{body}</div>')


def brand():
    html('<div class="gp-brand"><i></i>GraduPredict</div>')


def percent(value):
    return f"{value * 100:.1f}%"


def points(value):
    return f"{value * 100:+.1f}"


def outcome(prediction):
    return "Likely placed" if prediction == 1 else "At risk"


def heading(title, lead=""):
    html(f"<h1>{escape(title)}</h1>" + (f'<p class="gp-lead">{escape(lead)}</p>' if lead else ""))


def section(title, note=""):
    html(f"<h2>{escape(title)}</h2>" + (f'<p class="gp-soft">{escape(note)}</p>' if note else ""))


def chip(risk):
    return f'<span class="gp-chip" style="background:var(--{risk})">{risk} risk</span>'


# ==================================================
# THE CLIMB: probability as a position on a hill
# ==================================================

def _flag():
    return f'<i class="gp-flag" style="left:{_x(1)}%;top:{_y(1)}%"></i>'


def _band_labels(labels=None):
    labels = labels or [band[3] for band in BANDS]
    return "".join(
        f'<span class="gp-band" style="left:{_x(start / 100) + 1}%;width:{(end - start) * .84 - 1}%">{escape(label)}</span>'
        for (_, start, end, _), label in zip(BANDS, labels)
    )


def climb(probability, risk, before=None, small=False, animate=False):
    """One estimate on the hill. before: an earlier estimate, shown as a dashed ring."""
    x, y = _x(probability), _y(probability)
    was = f'<span class="gp-was" style="left:{_x(before)}%;top:{_y(before)}%"></span>' if before is not None else ""
    # Near the top the number moves beside the pin, so it does not cover the flag
    shift = "calc(-100% - 22px),-100%" if probability > 0.8 else f"-{probability * 100}%,calc(-100% - 22px)"
    label = f"Estimated chance of placement {percent(probability)}, {risk.lower()} risk"
    if before is not None:
        label += f", previously {percent(before)}"
    classes = "gp-climb" + (" gp-small" if small else "") + (" gp-play" if animate else "")
    html(
        f'<div class="{classes}" role="img" aria-label="{label}">{_flag()}{'' if small else _band_labels()}'
        f'<span class="gp-chip" style="color:var(--{risk})">{risk} risk</span>{was}'
        f'<span class="gp-pin" style="left:{x}%;top:{y}%"></span>'
        f'<span style="position:absolute;left:{x}%;top:{y}%;transform:translate({shift})">'
        f'<span class="gp-num" style="position:static">{percent(probability)}</span></span></div>'
    )


def class_climb(records):
    """Every student as a dot on the hill. records: (name, probability, risk)."""
    records = list(records)
    dots = "".join(
        f'<i class="gp-dot{" hot" if risk == "High" else ""}" title="{escape(str(name))}, {percent(p)}" '
        f'style="left:{_x(p)}%;top:calc({_y(p)}% - {(i * 3 % 5) * 17}px)"></i>'
        for i, (name, p, risk) in enumerate(records)
    )
    counts = [sum(r == band[0] for _, _, r in records) for band in BANDS]
    summary = ", ".join(f"{n} {band[0].lower()} risk" for n, band in zip(counts, BANDS))
    labels = [f"{n} {band[3][0].lower()}{band[3][1:]}" for n, band in zip(counts, BANDS)]
    html(f'<div class="gp-climb" role="img" aria-label="{summary}">{_flag()}{_band_labels(labels)}{dots}</div>')


# ==================================================
# FORM PIECES
# ==================================================

def steps(names, current):
    html(
        f'<p class="gp-soft">Step {current + 1} of {len(names)}</p><div class="gp-steps">' + "".join(
            f'<span class="{"done" if i < current else "now" if i == current else ""}"'
            f'{" aria-current=step" if i == current else ""}>{escape(name)}</span>'
            for i, name in enumerate(names)
        ) + "</div>"
    )


def field_error(message):
    html(f'<div class="gp-err">{escape(message)}</div>')


# ==================================================
# RESULT PIECES
# ==================================================

def next_steps(changes, title):
    """changes: (description, gain in probability)."""
    if not changes:
        html(
            f'<div class="gp-tile gp-peach"><h2>{escape(title)}</h2><p style="margin-top:12px">'
            "This estimate is already close to the top, so no single change moves it much.</p></div>"
        )
        return
    rows = "".join(
        f'<li><span class="gp-gain">{points(gain)} <small>points</small></span><span>{escape(text)}</span></li>'
        for text, gain in changes
    )
    html(
        f'<div class="gp-tile gp-peach"><h2>{escape(title)}</h2><ol class="gp-next">{rows}</ol>'
        '<p class="gp-soft">How far the model\'s estimate moves if only that one answer changes. '
        "It is a guide, not a promise.</p></div>"
    )


def model_comparison(result):
    models = "".join(
        f'<div class="gp-m"><div><span>{name}</span><b>{percent(p)}</b></div>'
        f'<div class="gp-track"><i style="width:{p * 100}%"></i></div><span class="gp-soft">{outcome(label)}</span></div>'
        for name, p, label in [
            ("Logistic Regression", result["logistic_probability"], result["logistic_prediction"]),
            ("Decision Tree", result["decision_tree_probability"], result["decision_tree_prediction"]),
        ]
    )
    if result["disagreement"]:
        title = "The two models disagree"
        note = "Treat this result with extra care. A teacher or career counsellor should review it."
    else:
        title = "Both models agree"
        note = "The comparison model reached the same outcome, so this result is not flagged for review."
    html(f'<div class="gp-tile gp-sky"><h2>{title}</h2>{models}<p class="gp-note">{note}</p></div>')


def factors(effects):
    biggest = max([abs(effect) for _, effect in effects] + [0.01])
    rows = ""
    for name, effect in effects:
        side, colour, word = ("right", "orange", "Lowers") if effect < 0 else ("left", "blue", "Raises")
        rows += (
            f'<div class="gp-f"><span>{escape(name)}</span><div role="img" aria-label="{word} the estimate">'
            f'<i style="{side}:50%;width:{abs(effect) / biggest * 48:.1f}%;background:var(--{colour})"></i></div></div>'
        )
    html(
        "<h2>What affected this estimate most</h2>"
        '<p class="gp-soft">Compared with the average student in the training data. '
        f"Orange, to the left, lowers the estimate. Blue, to the right, raises it.</p>{rows}"
    )


def rows(items):
    """items: (label, probability, risk)."""
    html("".join(
        f'<div class="gp-row"><span>{escape(str(label))}</span><b>{percent(p)}</b>'
        '<div class="gp-mini"><div class="gp-bar">'
        + "".join(
            f'<i class="{"on" if name == risk else ""}" style="width:{end - start}%"></i>'
            for name, start, end, _ in BANDS
        )
        + f'</div><b style="left:{p * 100}%"></b></div><span>{chip(risk)}</span></div>'
        for label, p, risk in items
    ))
