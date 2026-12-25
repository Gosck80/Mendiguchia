import pathlib
IMG = pathlib.Path(__file__).resolve().parents[2] / 'img'
W, H = 1600, 760
NIGHT, LINE, WHITE, SIG = '#0B0C0D', '#5C6166', '#ECEDEE', '#FF4D1A'
def save(name, body):
    (IMG / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="{NIGHT}"/>{body}</svg>\n')

# Solape del anillo opal con la carcasa, a escala: 150 px = 1 mm.
# Pared 1,2 = 0,55 (carcasa) + 0,15 (juego) + 0,5 (anillo); solape de 1,5 mm
M = 150
x0, y0 = 710, 300                      # cara exterior de la pared y arranque del solape
x1, x2, x3 = x0 + .55 * M, x0 + .70 * M, x0 + 1.2 * M
y1 = y0 + 1.5 * M
ju = .15 * M
sol = f'''<path d="M{x0} 60 H{x3} V{y0} H{x1} V{y1} H{x0}Z" fill="{WHITE}"/>
<path d="M{x2} {y0+ju} H{x3} V{y1+ju+120} H{x0} V{y1+ju} H{x2}Z" fill="#FFB27A"/>
<path d="M{x3+34} {y0+ju} V{y1+ju} M{x3+22} {y0+ju} h24 M{x3+22} {y1+ju} h24" stroke="{SIG}" stroke-width="3" fill="none"/>
<path d="M{x0} 120 H{x3}" stroke="{SIG}" stroke-width="3"/>
<g fill="#9AA0A6" font-family="Arial, sans-serif" font-size="24"><text x="{x0-40}" y="724" text-anchor="end">Exterior</text><text x="{x3+40}" y="724">Interior</text></g>'''
save('belug-solape.svg', sol)

# Altura y huella, a escala: 5 px = 1 m
G = 690
def view(cx, h, w, col, op):
    t = G - h * 5; a, b = cx - w * 2.5, cx + w * 2.5
    dron = f'<path d="M{cx-26} {t-8} H{cx+26} M{cx-26} {t-14} v6 M{cx+26} {t-14} v6 M{cx-38} {t-14} h24 M{cx+14} {t-14} h24" stroke="{WHITE}" stroke-width="3" fill="none"/><ellipse cx="{cx}" cy="{t-7}" rx="13" ry="6" fill="{WHITE}"/>'
    return f'<path d="M{cx} {t} L{a} {G} H{b}Z" fill="{col}" opacity="{op}"/><path d="M{cx} {t} L{a} {G} M{cx} {t} L{b} {G}" stroke="{col}" stroke-width="2"/><path d="M{a} {G} H{b}" stroke="{col}" stroke-width="7"/>{dron}'
save('belug-alturas.svg', f'<path d="M260 {G} H1300" stroke="{LINE}" stroke-width="2"/>' + view(690, 120, 155.9, '#9AA0A6', .16) + view(1190, 15, 19.5, SIG, .3))
