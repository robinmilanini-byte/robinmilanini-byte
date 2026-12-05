# -*- coding: utf-8 -*-
"""Genere l'animation LEGO du profil GitHub de Robin.

Sequence :
  1. les briques (rouge, bleu, jaune, vert) tombent une a une et assemblent
     le mot WORD, colonne par colonne, de bas en haut (facon Tetris/LEGO) ;
  2. une fois le nom complet, transition vers l'orange ;
  3. en fond, des cercles orange (degrades) grandissent en boucle.

Usage : python generate_lego_name.py  ->  lego_robin.svg
"""
import random
from xml.sax.saxutils import quoteattr

# --- Parametres personnalisables ---
WORD = "ROBIN"                 # nom assemble
CELL = 14                      # taille d'une brique en px
BRICK_STAGGER = 0.024          # delai entre deux briques (s)
DROP_S = 0.5                   # duree de la chute d'une brique (s)
LOOP_T = 9.0                   # duree totale de la boucle (s) : assemblage,
                               # orange + burst d'anneaux, pause, fondu, recommence
ORANGE = "#ff9800"             # orange final du nom
ORANGE2 = "#ffb300"            # variation orange
PALETTE = ["#e53935", "#1e88e5", "#fdd835", "#43a047"]  # brique rouge/bleu/jaune/vert
BG = "#171008"                 # fond sombre chaud
RINGS = [                      # anneaux concentriques : (rayon, couleur, delai)
                               # rayon x 1.75 doit couvrir le coin le plus lointain
    (70, "#ffab40", 0.00),
    (100, "#ff9800", 0.15),
    (130, "#ff6d00", 0.30),
    (160, "#f57c00", 0.45),
]
RING_S = 1.4                   # duree d'expansion d'un anneau (s)
GOL_START = 3.0                # la simulation GoL remplace l'overlay orange (s)
GOL_FRAME_MS = 140             # duree d'une generation GoL (ms)
SOUP_DENSITY = 0.16            # densite de la soupe cellulaire initiale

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


def brick(x, y, color, anim):
    """Une brique LEGO : carre + tenon (ellipse) sur le dessus."""
    px, py = x * CELL, y * CELL
    return (
        f'<g style="{anim}">'
        f'<rect x="{px}" y="{py}" width="{CELL - 2}" height="{CELL - 2}" '
        f'rx="2" fill="{color}"/>'
        f'<ellipse cx="{px + (CELL - 2) / 2}" cy="{py + 3}" rx="3.6" ry="1.7" '
        f'fill="rgba(255,255,255,0.30)"/>'
        f"</g>"
    )


def gol_init(name, cols, rows):
    """Grille GoL de depart : soupe aleatoire + cellules du nom."""
    random.seed(7)
    grid = [[0] * cols for _ in range(rows)]
    for y in range(rows):
        for x in range(cols):
            if random.random() < SOUP_DENSITY:
                grid[y][x] = 1
    for (x, y) in name:
        grid[y][x] = 1
    return grid


def gol_step(grid, name, cols, rows):
    """Une generation de Conway (tore), puis le nom se reforme : ses cellules
    sont re-injectees a chaque generation, il ne meurt jamais."""
    nxt = [[0] * cols for _ in range(rows)]
    for y in range(rows):
        for x in range(cols):
            n = sum(
                grid[(y + dy) % rows][(x + dx) % cols]
                for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dx, dy) != (0, 0)
            )
            nxt[y][x] = 1 if (grid[y][x] and n in (2, 3)) or (not grid[y][x] and n == 3) else 0
    for (x, y) in name:
        nxt[y][x] = 1
    return nxt


def gol_frame_svg(grid, name):
    """Une generation dessinee : cellules du nom en orange vif, le reste en
    orange plus doux."""
    parts = []
    for y in range(len(grid)):
        for x in range(len(grid[0])):
            if grid[y][x]:
                in_name = (x, y) in name
                color = ORANGE if in_name else ORANGE2
                op = "1" if in_name else "0.85"
                px, py = x * CELL, y * CELL
                parts.append(
                    f'<rect x="{px}" y="{py}" width="{CELL - 2}" '
                    f'height="{CELL - 2}" rx="3" fill="{color}" opacity="{op}"/>'
                )
    return "\n".join(parts)


def main():
    cells, cols, rows = name_cells()
    cw, ch = cols * CELL, rows * CELL
    build_end = len(cells) * BRICK_STAGGER + DROP_S
    # les anneaux partent a la fin de l'assemblage ; l'orange bascule quand
    # ils emergent visuellement de derriere le texte (+ ORANGE_DELAY)
    rings_at = build_end
    orange_at = build_end + 0.3

    # Toutes les animations durent LOOP_T et bouclent : les keyframes placent
    # chaque evenement a son instant (en %) dans le cycle, puis le maintiennent.
    def pct(t):
        return round(t / LOOP_T * 100, 3)

    # Une keyframe PAR brique : la chute est placee dans le cycle global,
    # donc toutes les briques se referment exactement a la meme seconde.
    # La chute elle-meme dure toujours DROP_S (attente au-dessus du cadre
    # pendant le delai, puis chute rapide) — identique a l'ancienne version.
    kf = []
    anims = []
    for i, (x, y) in enumerate(cells):
        d = i * BRICK_STAGGER
        hold = "" if d == 0 else f"{pct(d)}%{{opacity:0;transform:translateY(-{ch}px)}}"
        kf.append(
            f"@keyframes b{i}{{0%{{opacity:0;transform:translateY(-{ch}px)}}"
            f"{hold}"
            f"{pct(d + 0.2)}%{{opacity:1}}"
            f"{pct(d + DROP_S)}%{{transform:translateY(0)}}"
            f"100%{{opacity:1;transform:translateY(0)}}}}"
        )
        anims.append(f"animation:b{i} {LOOP_T}s cubic-bezier(.2,.7,.3,1.25) infinite both")

    css = (
        f"<style>"
        # fondu de sortie global (briques + orange) en fin de cycle
        f".fade{{animation:fade {LOOP_T}s linear infinite}} "
        f"@keyframes fade{{0%,{pct(LOOP_T - 1.0)}%{{opacity:1}}"
        f"100%{{opacity:0}}}} "
        # orange : bascule rapide quand les anneaux emergent ; l'overlay se
        # cache a GOL_START, ou les frames GoL prennent le relais
        f".o{{opacity:0;animation:reveal {LOOP_T}s linear infinite both}} "
        f"@keyframes reveal{{0%{{opacity:0}}{pct(orange_at)}%{{opacity:0}}"
        f"{pct(orange_at + 0.12)}%{{opacity:1}}"
        f"{pct(GOL_START)}%{{opacity:1}}"
        f"{pct(GOL_START + 0.02)}%{{opacity:0}}100%{{opacity:0}}}} "
        # frames GoL : chaque generation visible GOL_FRAME_MS (bascul discrete)
        f".g{{opacity:0;animation:gl {LOOP_T}s steps(1,end) infinite both}} "
        f"@keyframes gl{{0%{{opacity:0}}"
        f"0.02%{{opacity:1}}"
        f"{pct(GOL_FRAME_MS / 1000)}%{{opacity:0}}"
        f"100%{{opacity:0}}}} "
        # anneaux : expansion + fondu pendant RING_S, invisibles ensuite
        f".c{{transform-box:fill-box;transform-origin:center;opacity:0;"
        f"animation:grow {LOOP_T}s ease-out infinite both}} "
        f"@keyframes grow{{0%{{transform:scale(.2);opacity:0}}"
        f"1%{{opacity:.55}}"
        f"{pct(RING_S)}%{{transform:scale(1.75);opacity:0}}"
        f"100%{{transform:scale(1.75);opacity:0}}}}"
        + " ".join(kf) +
        f"</style>"
    )

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{cw}" height="{ch}" '
        f'viewBox="0 0 {cw} {ch}">',
        f'<rect width="{cw}" height="{ch}" fill="{BG}" rx="8"/>',
        css,
    ]

    # Anneaux concentriques centres (burst facon recompense), epais
    for i, (r, color, extra) in enumerate(RINGS):
        delay = round(rings_at + extra, 2)
        out.append(
            f'<circle class="c" style="animation-delay:{delay}s" '
            f'cx="{cw / 2}" cy="{ch / 2}" r="{r}" fill="none" '
            f'stroke="{color}" stroke-width="{45 + 15 * i}"/>'
        )

    # Groupe englobe : fondu de sortie commun a toutes les briques
    out.append('<g class="fade">')

    # Phase 1 : briques colorees qui tombent
    for i, (x, y) in enumerate(cells):
        out.append(brick(x, y, PALETTE[i % len(PALETTE)], anims[i]))

    # Phase 2 : le nom complet passe en orange (copie par-dessus, reveal)
    for i, (x, y) in enumerate(cells):
        color = ORANGE if (x + y) % 4 else ORANGE2
        out.append(brick(x, y, color, f"animation:reveal {LOOP_T}s linear infinite both"))

    # Phase 3 : effet Game of Life — le nom orange devient une simulation
    # vivante (soupe cellulaire autour, nom reforme a chaque generation)
    name_set = set(cells)
    grid = gol_init(name_set, cols, rows)
    n_frames = int((LOOP_T - 1.0 - GOL_START) / (GOL_FRAME_MS / 1000))
    for i in range(n_frames):
        out.append(f'<g class="g" style="animation-delay:'
                   f'{round(GOL_START + i * GOL_FRAME_MS / 1000, 3)}s">')
        out.append(gol_frame_svg(grid, name_set))
        out.append("</g>")
        grid = gol_step(grid, name_set, cols, rows)

    out.append("</g>")
    out.append("</svg>")
    svg = "\n".join(out)
    with open("lego_robin.svg", "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"OK : {len(svg) // 1024} Ko, {len(cells)} briques, boucle {LOOP_T}s "
          f"(orange a {orange_at:.2f}s, GoL : {n_frames} generations)")


if __name__ == "__main__":
    main()
