# Diagram

`agentbus-architecture.svg` is the source. The PNG (2040 × 2400) and PDF
(510 × 600 pt) are rendered from it with CairoSVG. Palette: deep navy
`#152035` with antique gold `#B8966A`.

To regenerate after editing the SVG:

```
pip install cairosvg
python3 -c "import cairosvg as c; s='assets/agentbus-architecture.svg'; c.svg2png(url=s, write_to='assets/agentbus-architecture.png', output_width=2040, output_height=2400); c.svg2pdf(url=s, write_to='assets/agentbus-architecture.pdf')"
```
