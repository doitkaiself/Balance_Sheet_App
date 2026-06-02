"""共通ウィジェット"""

import tkinter as tk
from tkinter import messagebox
from app.config import FONT_SIZE_NORMAL, COLOR_BG


# ─── ダイアログ中央表示ヘルパー ───────────────────────────────────────────────

def _make_centered_parent(widget):
    """
    messagebox の parent に渡す透明な 1x1 ウィンドウを画面中央に作成して返す。
    messagebox は parent の中央付近に表示されるため、
    これを使うことでどのウィンドウ位置・サイズでも画面中央に表示される。
    """
    root = widget.winfo_toplevel()
    sw = root.winfo_screenwidth()
    sh = root.winfo_screenheight()
    tmp = tk.Toplevel(root)
    tmp.geometry(f"1x1+{sw // 2}+{sh // 2}")
    tmp.attributes("-alpha", 0.0)   # 透明にして見えなくする
    tmp.lift()
    return tmp


def ask_yesno(widget, title, message, **kwargs):
    """はい／いいえ ダイアログを画面中央に表示する"""
    tmp = _make_centered_parent(widget)
    result = messagebox.askyesno(title, message, parent=tmp, **kwargs)
    tmp.destroy()
    return result


def show_info(widget, title, message, **kwargs):
    """情報ダイアログを画面中央に表示する"""
    tmp = _make_centered_parent(widget)
    messagebox.showinfo(title, message, parent=tmp, **kwargs)
    tmp.destroy()


def show_error(widget, title, message, **kwargs):
    """エラーダイアログを画面中央に表示する"""
    tmp = _make_centered_parent(widget)
    messagebox.showerror(title, message, parent=tmp, **kwargs)
    tmp.destroy()


class RoundedButton(tk.Canvas):
    """
    角丸ボタン。
    Tkinter の tk.Button は角丸に対応していないため、
    Canvas 上に smooth polygon で描画して実現する。
    初回は create_polygon/create_text でアイテムを生成し、
    以降は itemconfig で色だけ更新することで
    delete("all") の初期化タイミング問題を回避している。
    """

    def __init__(
        self, parent, text, command=None,
        bg_color="#2563EB", fg_color="white",
        width=160, height=50, radius=12,
        font=None, state="normal",
        **kwargs,
    ):
        try:
            parent_bg = parent.cget("bg")
        except Exception:
            parent_bg = COLOR_BG

        super().__init__(
            parent,
            width=width, height=height,
            highlightthickness=0,
            bg=parent_bg,
            cursor="hand2",
            **kwargs,
        )
        self._text = text
        self._command = command
        self._bg_color = bg_color
        self._hover_color = self._darken(bg_color)
        self._disabled_color = "#9CA3AF"
        self._fg_color = fg_color
        self._btn_w = width
        self._btn_h = height
        self._r = radius
        self._font = font or ("Yu Gothic UI", FONT_SIZE_NORMAL)
        self._enabled = (state == "normal")

        # キャンバスアイテムの ID（初回 None、create 後に設定）
        self._shape_id = None
        self._text_id = None

        self._redraw()
        self._bind_events()

    # ── 描画 ──────────────────────────────────────────────────
    def _redraw(self, fill=None):
        """角丸四角形とテキストを描画・更新する"""
        if fill is None:
            fill = self._bg_color if self._enabled else self._disabled_color

        x1, y1, x2, y2, r = 2, 2, self._btn_w - 2, self._btn_h - 2, self._r
        points = [
            x1 + r, y1, x2 - r, y1,
            x2, y1, x2, y1 + r,
            x2, y2 - r, x2, y2,
            x2 - r, y2, x1 + r, y2,
            x1, y2, x1, y2 - r,
            x1, y1 + r, x1, y1,
        ]

        if self._shape_id is None:
            # 初回：アイテムを新規作成（delete は使わない）
            self._shape_id = self.create_polygon(
                points, smooth=True, fill=fill, outline=""
            )
            self._text_id = self.create_text(
                self._btn_w // 2, self._btn_h // 2,
                text=self._text,
                fill=self._fg_color,
                font=self._font,
                anchor="center",
            )
        else:
            # 2回目以降：色だけ更新
            self.itemconfig(self._shape_id, fill=fill)

    # ── イベント ──────────────────────────────────────────────
    def _bind_events(self):
        self.bind("<Button-1>", self._on_click)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)

    def _on_click(self, _):
        if self._enabled and self._command:
            self._command()

    def _on_enter(self, _):
        if self._enabled:
            self._redraw(self._hover_color)

    def _on_leave(self, _):
        if self._enabled:
            self._redraw()

    # ── 状態変更（tk.Button 互換） ────────────────────────────
    def config(self, **kwargs):
        if "state" in kwargs:
            self._enabled = (kwargs.pop("state") == "normal")
            self._redraw()
        if "command" in kwargs:
            self._command = kwargs.pop("command")
        if kwargs:
            super().config(**kwargs)

    configure = config

    # ── ユーティリティ ────────────────────────────────────────
    @staticmethod
    def _darken(hex_color, factor=0.82):
        """ホバー時の色（少し暗くする）を生成する"""
        h = hex_color.lstrip("#")
        r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
        return "#{:02x}{:02x}{:02x}".format(
            max(0, int(r * factor)),
            max(0, int(g * factor)),
            max(0, int(b * factor)),
        )
