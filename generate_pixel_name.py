# -*- coding: utf-8 -*-
"""Genere l'animation du profil GitHub de Robin — style pixel art / grille
Game of Life (le GoL comme filtre visuel, pas comme simulation).

Sequence (boucle de LOOP_T secondes) :
  1. les cellules colorees (rouge, bleu, jaune, vert) tombent une a une et
     assemblent le mot WORD, colonne par colonne, de bas en haut ;
  2. une fois le mot complet, il passe en orange ;
  3. burst d'anneaux pixelises : des cercles de cellules s'expandent par pas
     discrets jusqu'a remplir le cadre ;
  4. fondu de sortie, puis la boucle recommence.

Usage : python generate_pixel_name.py  ->  pixel_robin.svg
"""
import math

# --- Parametres personnalisables ---
WORD = "ROBIN"                 # nom assemble
CELL = 14                      # taille d'une cellule en px
BRICK_STAGGER = 0.024          # delai entre deux cellules (s)
DROP_S = 0.5                   # duree de la chute d'une cellule (s)
LOOP_T = 9.0                   # duree totale de la boucle (s)
ORANGE = "#ff9800"             # orange final du nom
ORANGE2 = "#ffb300"            # variation orange
PALETTE = ["#e53935", "#1e88e5", "#fdd835", "#43a047"]  # rouge/bleu/jaune/vert
BG = "#171008"                 # fond sombre chaud
GRID_OPACITY = 0.05            # grille de fond discrete (effet plateau GoL)
RINGS = [                      # anneaux pixelises : (couleur, delai)
    ("#ffab40", 0.00),
    ("#ff9800", 0.15),
    ("#ff6d00", 0.30),
    ("#f57c00", 0.45),
]
RING_S = 0.9                   # duree d'expansion d'un anneau (s)
RING_STEPS = 10                # nombre de pas discrets d'expansion
RING_THICK = 1.2               # epaisseur en cellules (rayon +/- RING_THICK)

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
    cols, rows = w + 8, 14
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


def cell(x, y, color, anim, opacity="1"):
    """Une cellule de la grille (pixel art : carre plein, sans tenon)."""
    px, py = x * CELL, y * CELL
    return (
        f'<g style="{anim}">'
        f'<rect x="{px}" y="{py}" width="{CELL - 1}" height="{CELL - 1}" '
        f'fill="{color}" opacity="{opacity}"/>'
        f"</g>"
    )


def ring_frame_cells(radius, cols, rows):
    """Cellules formant un cercle de rayon donne (en cellules) sur la grille."""
    cx, cy = (cols - 1) / 2, (rows - 1) / 2
    out = []
    for y in range(rows):
        for x in range(cols):
            if abs(math.hypot(x - cx, y - cy) - radius) <= RING_THICK:
                out.append((x, y))
    return out


def ring_group(cells_xy, color, delay):
    """Un pas d'expansion d'anneau : visible GOL-free 0.14s via la regle gl."""
    parts = [f'<g class="g" style="animation-delay:{delay}s">']
    for x, y in cells_xy:
        parts.append(
            f'<rect x="{x * CELL}" y="{y * CELL}" width="{CELL - 1}" '
            f'height="{CELL - 1}" fill="{color}" opacity="0.9"/>'
        )
    parts.append("</g>")
    return "\n".join(parts)


def main():
    cells, cols, rows = name_cells()
    cw, ch = cols * CELL, rows * CELL
    build_end = len(cells) * BRICK_STAGGER + DROP_S
    rings_at = build_end
    orange_at = build_end + 0.3

    def pct(t):
        return round(t / LOOP_T * 100, 3)

    # Une keyframe PAR cellule : la chute est placee dans le cycle global
    # (toutes les cellules se referment exactement a LOOP_T), la chute dure
    # toujours DROP_S apres une attente au-dessus du cadre.
    kf = []
    anims = []
    for i, (x, y) in enumerate(cells):
        d = i * BRICK_STAGGER
        hold = "" if d == 0 else f"{pct(d)}%{{opacity:0;transform:translateY(-{ch}px)}}"
        kf.append(
            f"@keyframes c{i}{{0%{{opacity:0;transform:translateY(-{ch}px)}}"
            f"{hold}"
            f"{pct(d + 0.2)}%{{opacity:1}}"
            f"{pct(d + DROP_S)}%{{transform:translateY(0)}}"
            f"100%{{opacity:1;transform:translateY(0)}}}}"
        )
        anims.append(f"animation:c{i} {LOOP_T}s cubic-bezier(.2,.7,.3,1.25) infinite both")

    # fenetre de visibilite d'un pas d'anneau : BRICK_STAGGER-Free 0.14s
    step_s = RING_S / RING_STEPS
    css = (
        f"<style>"
        # fondu de sortie global (cellules + orange) en fin de cycle
        f".fade{{animation:fade {LOOP_T}s linear infinite}} "
        f"@keyframes fade{{0%,{pct(LOOP_T - 1.0)}%{{opacity:1}}"
        f"100%{{opacity:0}}}} "
        # orange : bascule rapide quand les anneaux pixelises emergent
        f".o{{opacity:0;animation:reveal {LOOP_T}s linear infinite both}} "
        f"@keyframes reveal{{0%{{opacity:0}}{pct(orange_at)}%{{opacity:0}}"
        f"{pct(orange_at + 0.12)}%{{opacity:1}}100%{{opacity:1}}}} "
        # pas d'anneau : visible 0.14s (bascul discrete), invisible sinon
        f".g{{opacity:0;animation:gl {LOOP_T}s steps(1,end) infinite both}} "
        f"@keyframes gl{{0%{{opacity:0}}"
        f"0.02%{{opacity:1}}"
        f"{pct(step_s)}%{{opacity:0}}"
        f"100%{{opacity:0}}}}"
        + " ".join(kf) +
        f"</style>"
    )

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{cw}" height="{ch}" '
        f'viewBox="0 0 {cw} {ch}">',
        f'<rect width="{cw}" height="{ch}" fill="{BG}" rx="8"/>',
        css,
    ]

    # Grille de fond discrete (effet plateau Game of Life)
    out.append('<g opacity="{:.2f}">'.format(GRID_OPACITY))
    for y in range(rows):
        for x in range(cols):
            out.append(
                f'<rect x="{x * CELL}" y="{y * CELL}" width="{CELL - 1}" '
                f'height="{CELL - 1}" fill="#ff9800"/>'
            )
    out.append("</g>")

    # Anneaux pixelises : sequences de pas discrets par anneau
    r_start, r_end = 3.0, math.hypot((cols - 1) / 2, (rows - 1) / 2) + 1
    for color, extra in RINGS:
        for s in range(RING_STEPS):
            radius = r_start + (r_end - r_start) * s / (RING_STEPS - 1)
            delay = round(rings_at + extra + s * step_s, 3)
            out.append(ring_group(ring_frame_cells(radius, cols, rows), color, delay))

    # Groupe englobe : fondu de sortie commun
    out.append('<g class="fade">')

    # Phase 1 : cellules colorees qui tombent
    for i, (x, y) in enumerate(cells):
        out.append(cell(x, y, PALETTE[i % len(PALETTE)], anims[i]))

    # Phase 2 : le mot complet passe en orange (copie par-dessus, reveal)
    for i, (x, y) in enumerate(cells):
        color = ORANGE if (x + y) % 4 else ORANGE2
        out.append(cell(x, y, color, f"animation:reveal {LOOP_T}s linear infinite both"))

    out.append("</g>")
    out.append("</svg>")
    svg = "\n".join(out)
    with open("pixel_robin.svg", "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"OK : {len(svg) // 1024} Ko, {len(cells)} cellules, boucle {LOOP_T}s "
          f"(orange a {orange_at:.2f}s, {RING_STEPS} pas d'anneau x {len(RINGS)})")


if __name__ == "__main__":
    main()
