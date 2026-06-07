"""シャムネコアイコン生成スクリプト"""

from PIL import Image, ImageDraw


def draw_cat(size):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    s = size / 256

    def sc(v):
        return v * s

    # ── 色定義 ──────────────────────────────────────────────
    CREAM     = (245, 235, 210, 255)   # 体色（クリーム）
    SEAL      = (72,  45,  28, 255)    # シールポイント（濃茶）
    BLUE_EYE  = (90, 175, 220, 255)    # 青い瞳
    PUPIL     = (15,  15,  25, 255)    # 縦長の瞳孔
    PINK      = (230, 160, 155, 255)   # 鼻・耳の内側
    HIGHLIGHT = (255, 255, 255, 210)   # 目のハイライト
    WHISKER   = (190, 185, 175, 180)   # ひげ

    # ── 頭（楕円）────────────────────────────────────────────
    hx, hy, hr = sc(128), sc(148), sc(88)
    draw.ellipse([hx - hr, hy - hr * 0.9, hx + hr, hy + hr], fill=CREAM)

    # ── 耳（左）──────────────────────────────────────────────
    draw.polygon([(sc(62), sc(90)), (sc(42), sc(18)), (sc(108), sc(68))], fill=SEAL)
    draw.polygon([(sc(65), sc(82)), (sc(54), sc(34)), (sc(100), sc(70))], fill=PINK)

    # ── 耳（右）──────────────────────────────────────────────
    draw.polygon([(sc(194), sc(90)), (sc(214), sc(18)), (sc(148), sc(68))], fill=SEAL)
    draw.polygon([(sc(191), sc(82)), (sc(202), sc(34)), (sc(156), sc(70))], fill=PINK)

    # ── シールポイントマスク（顔の中心部）────────────────────
    mask = [
        (sc(86),  sc(112)),
        (sc(128), sc(102)),
        (sc(170), sc(112)),
        (sc(178), sc(158)),
        (sc(162), sc(196)),
        (sc(128), sc(202)),
        (sc(94),  sc(196)),
        (sc(78),  sc(158)),
    ]
    draw.polygon(mask, fill=SEAL)

    # ── 目（左）──────────────────────────────────────────────
    elx, ely, er = sc(100), sc(147), sc(20)
    draw.ellipse([elx - er, ely - er * 0.72, elx + er, ely + er * 0.72], fill=BLUE_EYE)
    draw.ellipse([elx - sc(5.5), ely - er * 0.67, elx + sc(5.5), ely + er * 0.67], fill=PUPIL)
    draw.ellipse([elx - sc(9), ely - sc(12), elx - sc(3), ely - sc(6)], fill=HIGHLIGHT)

    # ── 目（右）──────────────────────────────────────────────
    erx, ery = sc(156), sc(147)
    draw.ellipse([erx - er, ery - er * 0.72, erx + er, ery + er * 0.72], fill=BLUE_EYE)
    draw.ellipse([erx - sc(5.5), ery - er * 0.67, erx + sc(5.5), ery + er * 0.67], fill=PUPIL)
    draw.ellipse([erx - sc(9), ery - sc(12), erx - sc(3), ery - sc(6)], fill=HIGHLIGHT)

    # ── 鼻 ────────────────────────────────────────────────────
    draw.polygon([(sc(122), sc(170)), (sc(134), sc(170)), (sc(128), sc(179))], fill=PINK)

    # ── 口 ────────────────────────────────────────────────────
    lw = max(1, int(sc(1.8)))
    draw.arc([sc(115), sc(173), sc(128), sc(184)], 0, 180, fill=SEAL, width=lw)
    draw.arc([sc(128), sc(173), sc(141), sc(184)], 0, 180, fill=SEAL, width=lw)

    # ── ひげ（左）────────────────────────────────────────────
    ww = max(1, int(sc(1.2)))
    draw.line([(sc(35), sc(163)), (sc(108), sc(170))], fill=WHISKER, width=ww)
    draw.line([(sc(35), sc(174)), (sc(108), sc(174))], fill=WHISKER, width=ww)
    draw.line([(sc(35), sc(185)), (sc(108), sc(178))], fill=WHISKER, width=ww)

    # ── ひげ（右）────────────────────────────────────────────
    draw.line([(sc(221), sc(163)), (sc(148), sc(170))], fill=WHISKER, width=ww)
    draw.line([(sc(221), sc(174)), (sc(148), sc(174))], fill=WHISKER, width=ww)
    draw.line([(sc(221), sc(185)), (sc(148), sc(178))], fill=WHISKER, width=ww)

    return img


# 各サイズを生成して .ico に保存
sizes = [256, 128, 64, 48, 32, 16]
images = [draw_cat(s) for s in sizes]
images[0].save(
    "icon.ico",
    format="ICO",
    sizes=[(s, s) for s in sizes],
    append_images=images[1:],
)
print("icon.ico を作成しました")
