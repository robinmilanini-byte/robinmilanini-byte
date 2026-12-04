# -*- coding: utf-8 -*-
"""Genere un SVG anime du Jeu de la Vie (Conway), personnalise pour le
profil GitHub de Robin : les cellules naissent du mot "ROBIN" puis evoluent,
dans le style grille de contributions GitHub (vert sur fond sombre).

Usage : python generate_game_of_life.py  ->  animated_game_of_life.svg
"""
import random

# --- Parametres personnalisables ---
WORD = "ROBIN"          # motif de depart (pixel art 5x7 par lettre)
COLS, ROWS = 44, 18     # taille de la grille
CELL = 14               # taille d'une cellule en px
FRAMES = 70             # duree de la boucle (generations)
FRAME_MS = 140          # duree d'une generation en ms
ALIVE = "#39d353"       # vert contribution GitHub
ALIVE2 = "#26a641"      # deuxieme teinte (variation par cellule)
BG = "#0d1117"          # fond sombre GitHub
DEAD = "#161b22"        # cellules mortes (subtiles)
GLIDERS = 3             # nombre de planeurs ajoutes pour animer la fin

# Police pixel 5x7 (colonnes de bits, ligne par ligne)
FONT = {
    "R": [0b11110, 0b10001, 0b10001, 0b11110, 0b10100, 0b10010, 0b10001],
    "O": [0b01110, 0b10001, 0b10001, 0b10001, 0b10001, 0b10001, 0b01110],
    "B": [0b11110, 0b10001, 0b10001, 0b11110, 0b10001, 0b10001, 0b11110],
    "I": [0b11111, 0b00100, 0b00100, 0b00100, 0b00100, 0b00100, 0b11111],
    "N": [0b10001, 0b11001, 0b10101, 0b10011, 0b10001, 0b10001, 0b10001],
}


def seed_grid():
    grid = [[0] * COLS for _ in range(ROWS)]
    # Motif "ROBIN" centre
    w = len(WORD) * 6 - 1
    x0 = (COLS - w) // 2
    y0 = (ROWS - 7) // 2
    for i, ch in enumerate(WORD):
        for y, bits in enumerate(FONT[ch]):
            for x in range(5):
                if bits & (1 << (4 - x)):
                    grid[y0 + y][x0 + i * 6 + x] = 1
    # Planeurs pour relancer l'evolution quand le motif s'est stabilise
    random.seed(42)
    for _ in range(GLIDERS):
        gx, gy = random.randint(2, COLS - 6), random.randint(2, ROWS - 6)
        for dx, dy in [(1, 0), (2, 1), (0, 2), (1, 2), (2, 2)]:
            grid[gy + dy][gx + dx] = 1
    return grid


def step(grid):
    nxt = [[0] * COLS for _ in range(ROWS)]
    for y in range(ROWS):
        for x in range(COLS):
            n = sum(
                grid[(y + dy) % ROWS][(x + dx) % COLS]
                for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dx, dy) != (0, 0)
            )
            nxt[y][x] = 1 if (grid[y][x] and n in (2, 3)) or (not grid[y][x] and n == 3) else 0
    return nxt


def frame_svg(grid, idx, total, dur):
    # Animation CSS : une seule regle @keyframes partagee, chaque frame n'a
    # qu'un animation-delay. Base opacity 0, visible pendant la 1re fraction
    # du cycle, masquee ensuite. steps(1,end) = bascule instantanee.
    delay = round(idx * dur / 1000, 3)
    parts = [f'<g class="f" style="animation-delay:{delay}s">']
    for y in range(ROWS):
        for x in range(COLS):
            if grid[y][x]:
                color = ALIVE if (x + y) % 4 else ALIVE2
                parts.append(
                    f'<rect x="{x * CELL}" y="{y * CELL}" width="{CELL - 2}" '
                    f'height="{CELL - 2}" rx="3" fill="{color}"/>'
                )
    parts.append("</g>")
    return "\n".join(parts)


def css_block(total, dur):
    # Fenetre visible : 1/total du cycle, moins une micro-pause anti-chevauchement
    show_pct = round(100 * (total - 0.4) / (total * total), 4)
    return (
        f"<style>"
        f".f{{opacity:0;animation:gl {dur / 1000}s steps(1,end) infinite}} "
        f"@keyframes gl{{0%{{opacity:1}}{show_pct}%{{opacity:1}}"
        f"{round(show_pct + 0.01, 4)}%{{opacity:0}}100%{{opacity:0}}}}"
        f"</style>"
    )


def main():
    grid = seed_grid()
    dur = FRAME_MS * FRAMES
    w, h = COLS * CELL, ROWS * CELL
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}">',
        f'<rect width="{w}" height="{h}" fill="{BG}" rx="8"/>',
        css_block(FRAMES, dur),
    ]
    frames = []
    for i in range(FRAMES):
        frames.append(frame_svg(grid, i, FRAMES, dur))
        grid = step(grid)
    out.extend(frames)
    out.append("</svg>")
    svg = "\n".join(out)
    with open("game_of_life.svg", "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"OK : {len(svg) // 1024} Ko, {FRAMES} frames")


if __name__ == "__main__":
    main()
