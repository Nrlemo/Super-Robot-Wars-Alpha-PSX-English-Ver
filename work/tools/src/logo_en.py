"""Logo en inglés (G21, `TITLE/TITLEDAT.BIN` #4): borrador RGB → paleta fija de la textura (#21).

Uso:
  logo_en.py <borrador> <TITLEDAT_in> <TITLEDAT_out> [preview.png] [G21.png] [capa_alfa.png]

G21.png (PNG indexado con la CLUT original) es lo que consume `build_all.py` (etapa graphics) desde
work/gfx/render/out/. Fuente del borrador: work/gfx/logo/borrador_en.jpg.

Borra el texto japonés (a la izquierda de EDGE) de la textura, reduce el borrador, le quita el fondo blanco y lo cuantiza a
la CLUT original (índice 0 = transparente). La α y la cola (tira inferior) no se tocan; el texto queda detrás.
"""
import os
import sys
from collections import deque

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageChops

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tim  # noqa: E402

N = 4                  # TIM #4 de TITLEDAT.BIN
# Borde izquierdo de la α por fila (y, x): a su izquierda, texto japonés (se borra); el texto nuevo va detrás.
EDGE = [(35, 203), (42, 196), (50, 197), (62, 192), (74, 189), (90, 186), (106, 184), (125, 184)]
BOX = (15, 35, 201, 107)  # x0, y0, x1, y1 donde entra el nuevo texto (se ajusta a este ancho/alto)
SHARP, SAT, CONTRAST = 140, 1.15, 1.08   # afilado, saturación y contraste previos a la cuantización
Y_FIT, Y_EDGE = (28, 105), (44, 102)  # filas para ajustar la curva del borde / filas donde se redibuja
# perfil del contorno exterior de la α (medido en su tope), de afuera hacia adentro: (hasta px, color); None = cuerpo
PROF = [(1.0, (40, 40, 40)), (2.2, (176, 176, 180)), (3.6, (148, 148, 154)), (5.0, (24, 24, 26)), (6.0, None)]
ROWS = (15, 125)       # franja superior de la textura


def key_white(im, tol=235):
    """Quita el fondo blanco conectado con el borde (el blanco interior del logo se conserva)."""
    a = np.array(im.convert('RGB')).astype(int)
    h, w, _ = a.shape
    bg = (a.min(2) >= tol)
    out = np.zeros((h, w), bool)
    q = deque([(y, x) for y in (0, h - 1) for x in range(w)] + [(y, x) for x in (0, w - 1) for y in range(h)])
    while q:
        y, x = q.popleft()
        if 0 <= y < h and 0 <= x < w and bg[y, x] and not out[y, x]:
            out[y, x] = True
            q.extend([(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)])
    rgba = np.dstack([a, np.where(out, 0, 255)]).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA')


FONT = '/usr/share/fonts/truetype/noto/NotoSans-ExtraCondensedBlack.ttf'
TEXT = 'SUPER ROBOT WARS'
SS = 4  # supersampling del render nativo
PAD_L, PAD_R = 9, 12  # px de la placa a la izquierda/derecha del texto (la derecha queda bajo la α)


def lerp(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def render_nativo(w, h, text=TEXT, font=FONT, slant=0.2, frame=3.4, plate=3.0, margin=3.5, shadow=True):
    """Placa inclinada (marco plateado + fondo negro) con el texto dibujado a mano: contorno, bisel y degradado
    naranja con el corte brillante a media altura, como el original. Devuelve RGBA de w×h."""
    W, H = w * SS, h * SS
    sh = slant * (H - 1)  # desplazamiento horizontal entre la base y el techo (la placa se inclina a la derecha)

    def poly(inset):
        i = inset * SS
        return [(sh + i * 1.4, i), (W - 1 - i * 0.2, i), (W - 1 - sh - i * 0.2, H - 1 - i), (i * 0.2, H - 1 - i)]
    img = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # placa: mismo perfil que el contorno de la α (oscuro, gris claro, gris, oscuro) para que las barras empalmen
    d.polygon(poly(0), fill=(40, 40, 40, 255))
    d.polygon(poly(0.9), fill=(176, 176, 180, 255))
    d.polygon(poly(1.9), fill=(148, 148, 154, 255))
    d.polygon(poly(frame), fill=(24, 24, 26, 255))
    d.polygon(poly(frame + 0.8), fill=(8, 6, 6, 255))
    # texto: máscara a tamaño completo, luego se inclina con la placa
    top, bot = int((margin + 1) * SS), int(H - (margin + 1) * SS)
    bh = bot - top
    left, right = int(PAD_L * SS), int(W - PAD_R * SS)
    s_t = slant * 0.9  # el texto se inclina con la placa
    bw = int(right - left - s_t * bh)
    f = ImageFont.truetype(font, bh)
    m = Image.new('L', (W * 6, H * 2), 0)
    ImageDraw.Draw(m).text((0, 0), text, font=f, fill=255)
    m = m.crop(m.getbbox()).resize((bw, bh), Image.LANCZOS)
    m = m.transform((bw + int(s_t * bh) + 1, bh), Image.AFFINE, (1, s_t, -s_t * bh, 0, 1, 0), Image.BICUBIC)
    T = Image.new('L', (W, H), 0)
    T.paste(m, (left, top))
    T = T.point(lambda v: 255 if v > 110 else 0)
    R = SS
    outline = T.filter(ImageFilter.MaxFilter(2 * R + 1))
    inner = T.filter(ImageFilter.MinFilter(R + (R % 2 == 0)))
    if shadow:
        sdw = ImageChops.offset(outline, R, R)
        img.paste((40, 14, 4, 255), (0, 0), sdw)
    img.paste((0, 0, 0, 255), (0, 0), outline)
    # relleno con degradado vertical + bisel (anillo oscuro entre el borde y el relleno)
    ys = np.where(np.array(T).any(1))[0]
    y0, y1 = ys.min(), ys.max()
    g = np.zeros((H, W, 3), np.uint8)
    for y in range(H):
        t = min(max((y - y0) / max(y1 - y0, 1), 0), 1)
        if t < 0.5:
            c = lerp((255, 252, 232), (255, 205, 80), t / 0.5)
        else:
            c = lerp((240, 120, 12), (255, 176, 40), (t - 0.5) / 0.5) if t > 0.56 else (255, 232, 150)
        g[y] = c
    ring = Image.fromarray(np.where(np.array(T)[..., None] > 0, (150, 62, 8), 0).astype(np.uint8))
    img.paste(ring.convert('RGB'), (0, 0), T)
    fill = Image.fromarray(g)
    img.paste(fill, (0, 0), inner)
    return img.resize((w, h), Image.LANCZOS)


def ramp(v):
    return np.clip(v, 0, 1)


def compose_block(A, pal, used, trgb, talpha, x0, y0):
    """Compone en RGB (texto + α con borde izquierdo suave y contorno) y cuantiza a la CLUT.
    A: índices de la capa α (textura completa). El katakana tapaba el borde izquierdo de la α y le dejó dientes:
    se reemplaza por una curva suave con antialias, contorno negro y borde claro por fuera."""
    r0, r1 = ROWS
    H, Wd = r1 - r0, A.shape[1]
    Ab = A[r0:r1]
    C = np.zeros((H, Wd, 3))   # premultiplicado
    Ca = np.zeros((H, Wd))

    def over(rgb, a):
        nonlocal C, Ca
        C = rgb * a[..., None] + C * (1 - a[..., None])
        Ca = a + Ca * (1 - a)

    th, tw = talpha.shape
    tr = np.zeros((H, Wd, 3))
    ta = np.zeros((H, Wd))
    tr[y0 - r0:y0 - r0 + th, x0:x0 + tw] = trgb
    ta[y0 - r0:y0 - r0 + th, x0:x0 + tw] = talpha / 255
    over(tr, ta)
    # borde exterior de la α: curva única (polinomio) que pasa por el contorno real arriba (filas 28–44) y por el
    # cuerpo cortado (−2 px) donde lo tapaba el katakana
    fy, fx, fw = [], [], []
    for y in range(Y_FIT[0], Y_FIT[1]):
        nz = np.where(Ab[y - r0, 150:] != 0)[0]
        if len(nz):
            real = y < Y_EDGE[0]
            fy.append(y); fx.append(nz[0] + 150 - (0 if real else 2)); fw.append(3.0 if real else 1.0)
    cf = np.polyfit(fy, fx, 3, w=fw)
    xo, dxo = np.poly1d(cf), np.poly1d(cf).deriv()
    body = pal[Ab].astype(float)
    ba = (Ab != 0).astype(float)
    sub = (np.arange(4) + 0.5) / 4
    E = np.zeros((H, Wd, 3)); Ea = np.zeros((H, Wd)); Wt = np.zeros((H, Wd))
    for y in range(Y_EDGE[0] - 4, Y_EDGE[1] + 4):
        k = y - r0
        w = float(ramp(min(y - (Y_EDGE[0] - 4), Y_EDGE[1] + 3 - y) / 6))
        x_out = xo(y + 0.5)
        depth = int(PROF[-1][0])
        nz = np.where(Ab[k, int(x_out) + depth:] != 0)[0]
        fill = pal[Ab[k, int(x_out) + depth + nz[0]]].astype(float)  # plateado para cubrir muescas
        for x in range(int(x_out) - 2, int(x_out) + depth + 3):
            acc, acca = np.zeros(3), 0.0
            for sy in sub:
                yy = y + sy
                cos = 1 / np.sqrt(1 + dxo(yy) ** 2)
                for sx in sub:
                    e = (x + sx - xo(yy)) * cos   # distancia hacia adentro desde el borde exterior
                    if e < 0:
                        continue
                    c = None
                    for lim, col in PROF:
                        if e < lim:
                            c = np.array(col, float) if col is not None else None
                            break
                    if c is None:
                        c = body[k, x] if Ab[k, x] != 0 else fill
                    acc += c; acca += 1
            n = len(sub) ** 2
            E[k, x] = acc / max(acca, 1); Ea[k, x] = acca / n; Wt[k, x] = w
    # en la banda del borde manda la capa nueva; fuera de ella, la α original
    band = Wt > 0
    ba2 = np.where(band, Wt * Ea + (1 - Wt) * ba, ba)
    rgb2 = np.where(band[..., None], (Wt * Ea)[..., None] * E + ((1 - Wt) * ba)[..., None] * body, ba[..., None] * body)
    rgb2 = rgb2 / np.maximum(ba2[..., None], 1e-3)
    over(rgb2, ba2)
    rgb = C / np.maximum(Ca[..., None], 1e-3)
    pr = pal[None, None, used, :]
    rm = (rgb[:, :, None, 0] + pr[..., 0]) / 2
    dr, dg, db = (rgb[:, :, None, k] - pr[..., k] for k in range(3))
    q = used[((2 + rm / 256) * dr ** 2 + 4 * dg ** 2 + (2 + (255 - rm) / 256) * db ** 2).argmin(2)]
    q[Ca < 0.5] = 0
    return q


def build(src, titledat, out, preview=None, png=None, alpha_png=None):
    d = bytearray(open(titledat, 'rb').read())
    t = tim.scan(bytes(d))[N]
    pal = tim.bgr555(tim.cluts(bytes(d), t)[0])[:, :3].astype(int)
    used = np.arange(1, 236)
    idx = tim.indices(bytes(d), t).copy()
    # 1) borrar el texto japonés
    ys = np.arange(ROWS[0], ROWS[1])
    edge = np.interp(ys, [e[0] for e in EDGE], [e[1] for e in EDGE]).round().astype(int)
    rgba0 = tim.bgr555(tim.cluts(bytes(d), t)[0])[idx].astype(int)
    warm = (rgba0[..., 0] - rgba0[..., 2] > 30) & (rgba0[..., 3] > 0)
    for k, y in enumerate(ys):  # borde exacto: último píxel cálido (katakana) a la izquierda de la α, +2 de margen
        xs = np.where(warm[y, 150:199])[0]
        if len(xs) and xs.max() + 150 >= 180:
            edge[k] = xs.max() + 152
    edge = np.concatenate([edge[:1], np.array([int(np.median(edge[max(0, k - 1):k + 2])) for k in range(1, len(edge) - 1)]),
                           edge[-1:]])
    # capa α: lo que queda a la derecha del borde (la cola está en la tira inferior, intacta)
    alpha_layer = idx.copy()
    alpha_layer[ROWS[0]:ROWS[1]][np.arange(idx.shape[1])[None, :] < edge[:, None]] = 0
    alpha_layer[:ROWS[0]] = idx[:ROWS[0]]
    idx[ROWS[0]:ROWS[1]][np.arange(idx.shape[1])[None, :] < edge[:, None]] = 0
    # 2) borrador: sin fondo, recortado al contenido y reducido a BOX
    bw, bh = BOX[2] - BOX[0], BOX[3] - BOX[1]
    if src == 'nativo':
        im = render_nativo(bw, bh)
    else:
        im = key_white(Image.open(src))
        im = im.crop(im.getchannel('A').getbbox())
    sz = (bw, bh)  # se estira a la caja: el logo original es más alto que el borrador (≈2,6:1 vs 2,8:1)
    # reducir con alfa premultiplicado para que el borde no herede el blanco
    a = np.array(im).astype(float)
    a[..., :3] *= a[..., 3:] / 255
    sm = Image.fromarray(a.astype(np.uint8), 'RGBA')
    if src != 'nativo':
        sm = sm.resize(sz, Image.LANCZOS)
    f = np.array(sm).astype(float)
    alpha = f[..., 3]
    rgb = f[..., :3] / np.maximum(alpha[..., None] / 255, 1e-3)
    # afilado + contraste/saturación: a 60 px de alto los bordes finos se empastan
    sh = Image.fromarray(rgb.clip(0, 255).astype(np.uint8))
    if src != 'nativo':
        sh = sh.filter(ImageFilter.UnsharpMask(radius=1.0, percent=SHARP, threshold=2))
    sh = ImageEnhance.Color(sh).enhance(SAT)
    rgb = np.array(ImageEnhance.Contrast(sh).enhance(CONTRAST)).astype(float) if src != 'nativo' else np.array(sh).astype(float)
    # 3) componer (texto + α) en RGB y cuantizar a la CLUT
    x0 = BOX[0] + (bw - sz[0]) // 2
    y0 = BOX[1] + (bh - sz[1]) // 2
    idx[ROWS[0]:ROWS[1]] = compose_block(alpha_layer, pal, used, rgb, alpha, x0, y0)
    # 4) escribir
    d[t['pix_off']:t['pix_off'] + idx.size] = idx.astype(np.uint8).tobytes()
    open(out, 'wb').write(d)
    if alpha_png:
        al = tim.bgr555(tim.cluts(bytes(d), t)[0])[alpha_layer]
        Image.fromarray(al.astype(np.uint8), 'RGBA').save(alpha_png)
    if png:
        tim.save_png(tim.indexed_png(idx, tim.cluts(bytes(d), t)[0]), png)
    if preview:
        rgba = tim.bgr555(tim.cluts(bytes(d), t)[0])[idx]
        im2 = Image.fromarray(rgba.astype(np.uint8), 'RGBA')
        top = im2.crop((0, 15, 256, 125))
        tail = im2.crop((0, 140, 53, 224))
        c = Image.new('RGBA', (310, 110), (0, 0, 0, 0))
        c.alpha_composite(top, (0, 0))
        c.alpha_composite(tail, (256, 6))
        bg = Image.new('RGBA', c.size, (40, 40, 60, 255))
        bg.alpha_composite(c)
        bg.resize((c.width * 3, c.height * 3), Image.LANCZOS).save(preview)
    return sz, (x0, y0)


if __name__ == '__main__':
    print(build(sys.argv[1], sys.argv[2], sys.argv[3], *(sys.argv[4:7] + [None] * (7 - len(sys.argv)))))
