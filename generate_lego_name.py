# -*- coding: utf-8 -*-
"""Genere l'animation LEGO du profil GitHub de Robin.

Sequence :
  1. les briques (rouge, bleu, jaune, vert) tombent une a une et assemblent
     le mot WORD, colonne par colonne, de bas en haut (facon Tetris/LEGO) ;
  2. une fois le nom complet, transition vers l'orange ;
  3. en fond, des cercles orange (degrades) grandissent en boucle.

Usage : python generate_lego_name.py  ->  lego_robin.svg
"""
from xml.sax.saxutils import quoteattr

# --- Parametres personnalisables ---
WORD = "ROBIN"                 # nom assemble
CELL = 14                      # taille d'une brique en px
BRICK_STAGGER = 0.024          # delai entre deux briques (s)
DROP_S = 0.5                   # duree de la chute d'une brique (s)
ORANGE = "#ff9800"             # orange final du nom
ORANGE2 = "#ffb300"            # variation orange
PALETTE = ["#e53935", "#1e88e5", "#fdd835", "#43a047"]  # brique rouge/bleu/jaune/vert
BG = "#171008"                 # fond sombre chaud
CIRCLES = [                    # (cx relatif, cy relatif, rayon, couleur, delai)
    (0.22, 0.45, 70, "#ff9800", 0.0),
    (0.55, 0.30, 95, "#ff6d00", 0.7),
    (0.80, 0.60, 60, "#ffb300", 1.4),
    (0.40, 0.75, 80, "#f57c00", 2.1),
    (0.68, 0.85, 55, "#ffab40", 2.8),
]
CIRCLE_S = 3.4                 # duree d'un cycle de cercle (s)

# Police pixel 5x7 (bits par ligne)
FONT = {
    "R": [0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001],
    "O": [0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110],
    "B": [0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110],
    "I": [0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b11111],
    "N": [0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001],
}


def name_cells():
    """Cellules (colonne, ligne) du mot, avec decalage pour centrer."""
    w = len(WORD) * 6 - 1
    cols, rows = w + 8, 14          # marges pour les cercles
    x0 = (cols - w) // 2
    y0 = (rows - 7) // 2
    cells = []
    for i, ch in enumerate(WORD):
        for r, bits in enumerate(FONT[ch]):
            for c in range(5):
                if bits & (1 << (4 - c)):
                    cells.append((x0 + i * 6 + c, y0 + r))
    # ordre d'assemblage : lettre par lettre, colonne par colonne, bas -> haut
    cells.sort(key=lambda t: (t[0] // 6, t[0], -t[1]))
    return cells, cols, rows


def brick(x, y, color, cls, delay):
    """Une brique LEGO : carre + tenon (ellipse) sur le dessus."""
    px, py = x * CELL, y * CELL
    return (
        f'<g class="{cls}" style="animation-delay:{delay}s">'
        f'<rect x="{px}" y="{py}" width="{CELL - 2}" height="{CELL - 2}" '
        f'rx="2" fill="{color}"/>'
        f'<ellipse cx="{px + (CELL - 2) / 2}" cy="{py + 3}" rx="3.6" ry="1.7" '
        f'fill="rgba(255,255,255,0.30)"/>'
        f"</g>"
    )


def main():
    cells, cols, rows = name_cells()
    cw, ch = cols * CELL, rows * CELL
    build_end = len(cells) * BRICK_STAGGER + DROP_S

    css = (
        f"<style>"
        f".b{{opacity:0;animation:drop {DROP_S}s cubic-bezier(.2,.7,.3,1.25) both}} "
        f"@keyframes drop{{0%{{opacity:0;transform:translateY(-{ch}px)}}"
        f"55%{{opacity:1}}100%{{opacity:1;transform:translateY(0)}}}} "
        f".o{{opacity:0;animation:reveal .7s ease forwards}} "
        f"@keyframes reveal{{to{{opacity:1}}}} "
        f".c{{transform-box:fill-box;transform-origin:center;opacity:0;"
        f"animation:grow {CIRCLE_S}s ease-out infinite}} "
        f"@keyframes grow{{0%{{transform:scale(.25);opacity:.5}}"
        f"70%{{opacity:.12}}100%{{transform:scale(1.55);opacity:0}}}}"
        f"</style>"
    )

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{cw}" height="{ch}" '
        f'viewBox="0 0 {cw} {ch}">',
        f'<rect width="{cw}" height="{ch}" fill="{BG}" rx="8"/>',
        css,
    ]

    # Cercles orange en fond (demarrent apres l'assemblage)
    for fx, fy, r, color, extra in CIRCLES:
        cx, cy = fx * cw, fy * ch
        delay = round(build_end + 0.3 + extra, 2)
        out.append(
            f'<circle class="c" style="animation-delay:{delay}s" '
            f'cx="{cx}" cy="{cy}" r="{r}" fill="{color}"/>'
        )

    # Phase 1 : briques colorees qui tombent
    for i, (x, y) in enumerate(cells):
        out.append(brick(x, y, PALETTE[i % len(PALETTE)], "b",
                         round(i * BRICK_STAGGER, 3)))

    # Phase 2 : le nom complet passe en orange (copie par-dessus, reveal)
    orange_delay = round(build_end + 0.1, 2)
    for i, (x, y) in enumerate(cells):
        color = ORANGE if (x + y) % 4 else ORANGE2
        out.append(brick(x, y, color, "o", orange_delay))

    out.append("</svg>")
    svg = "\n".join(out)
    with open("lego_robin.svg", "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"OK : {len(svg) // 1024} Ko, {len(cells)} briques, "
          f"assemblage {build_end:.2f}s, orange a {build_end + 0.1:.2f}s")


if __name__ == "__main__":
    main()
