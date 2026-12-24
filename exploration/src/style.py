"""Shared chart style."""
import altair as alt
from common import ROOT
INK, MUTE, GRID, BG = "#0b0b0b", "#52514e", "#e1e0d9", "#fcfcfb"
C25, C26, GREY = "#eb6834", "#2a78d6", "#b9b8b1"
FONT = "Heiti TC"
YC = alt.Scale(domain=["2025", "2026"], range=[C25, C26])
Y = lambda **k: alt.Color("y:N", scale=YC, legend=alt.Legend(title=None, orient="top", direction="horizontal"), **k)


def save(ch, name, title, sub, w=680, h=340):
    ch = ch.properties(width=w, height=h, title=alt.TitleParams(title, subtitle=sub, anchor="start", offset=14, fontSize=22, subtitleFontSize=14, subtitleColor=MUTE, color=INK, font=FONT, subtitleFont=FONT, subtitlePadding=6))
    ch = ch.configure(font=FONT, background=BG, padding=22).configure_view(stroke=None).configure_axis(gridColor=GRID, domainColor="#c3c2b7", tickColor="#c3c2b7", labelColor=MUTE, titleColor=MUTE, labelFontSize=13, titleFontSize=13, titleFontWeight="normal").configure_legend(labelFontSize=14, symbolType="square")
    ch.save(ROOT / "figures" / f"{name}.png", scale_factor=2)


D = lambda rows: alt.Data(values=rows)
