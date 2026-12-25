import pathlib
IMG = pathlib.Path(__file__).resolve().parents[2] / 'img'
W, H = 1600, 760
NIGHT, LINE, WHITE, SIG = '#0B0C0D', '#5C6166', '#ECEDEE', '#FF4D1A'
def save(name, body):
    (IMG / name).write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="{NIGHT}"/>{body}</svg>\n')

# Sección genérica de carcasa: dos mitades de pared constante, con nervios y torreta en la superior
Y = 400
up = f'M450 {Y-6} L476 300 Q494 214 590 184 Q800 126 1010 184 Q1106 214 1124 300 L1150 {Y-6}'
lo = f'M450 {Y+6} L472 470 Q496 566 620 590 Q800 622 980 590 Q1104 566 1128 470 L1150 {Y+6}'
rib = lambda x, top, bot: f'<path d="M{x-8} {top} L{x+8} {top} L{x+5} {bot} L{x-5} {bot}Z" fill="{WHITE}"/>'
arrow = lambda x, y, d: f'<path d="M{x} {y} v{d*62} m-11 {-d*14} l11 {d*14} l11 {-d*14}" fill="none" stroke="{SIG}" stroke-width="3"/>'
inj = f'''<path d="{lo}" fill="none" stroke="{LINE}" stroke-width="26"/>
<path d="{up}" fill="none" stroke="{WHITE}" stroke-width="26"/>
{rib(640, 175, 300)}{rib(960, 175, 300)}
<path d="M768 160 L768 330 L790 330 L790 190 L810 190 L810 330 L832 330 L832 160Z" fill="{WHITE}"/>
<path d="M768 165 L716 172 L768 262Z M832 165 L884 172 L832 262Z" fill="{WHITE}" opacity=".72"/>
<path d="M380 {Y} H1220" stroke="{SIG}" stroke-width="3" stroke-dasharray="14 10"/>
<path d="M1150 {Y-6} V236" stroke="{SIG}" stroke-width="2" stroke-dasharray="5 6"/>
{arrow(800, 112, -1)}{arrow(800, 650, 1)}'''
save('belug-inyeccion.svg', inj)

# Altura y huella, a escala: 5 px = 1 m
G = 690
def view(cx, h, w, col, op):
    t = G - h * 5; a, b = cx - w * 2.5, cx + w * 2.5
    dron = f'<path d="M{cx-26} {t-8} H{cx+26} M{cx-26} {t-14} v6 M{cx+26} {t-14} v6 M{cx-38} {t-14} h24 M{cx+14} {t-14} h24" stroke="{WHITE}" stroke-width="3" fill="none"/><ellipse cx="{cx}" cy="{t-7}" rx="13" ry="6" fill="{WHITE}"/>'
    return f'<path d="M{cx} {t} L{a} {G} H{b}Z" fill="{col}" opacity="{op}"/><path d="M{cx} {t} L{a} {G} M{cx} {t} L{b} {G}" stroke="{col}" stroke-width="2"/><path d="M{a} {G} H{b}" stroke="{col}" stroke-width="7"/>{dron}'
save('belug-alturas.svg', f'<path d="M260 {G} H1300" stroke="{LINE}" stroke-width="2"/>' + view(690, 120, 160, '#9AA0A6', .16) + view(1190, 15, 20, SIG, .3))
