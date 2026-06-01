"""メイン画面（画面①）"""

import tkinter as tk
from tkinter import messagebox
from app.config import (
    APP_NAME, FONT_SIZE_TITLE, FONT_SIZE_NORMAL, FONT_SIZE_LARGE,
    COLOR_BG, COLOR_INCOME, COLOR_EXPENSE, COLOR_LIST, COLOR_CANCEL,
)
from app import database as db
from app.widgets import RoundedButton


class MainScreen(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=COLOR_BG)
        self.master = master
        self._build()

    def _build(self):
        """画面部品を配置する"""
        self.columnconfigure(0, weight=1)
        # 上下のスペーサー行（weight=1）でコンテンツを縦中央に寄せる
        self.rowconfigure(0, weight=1)   # 上部余白（伸縮）
        self.rowconfigure(5, weight=1)   # 下部余白（伸縮）

        # タイトル（row=1）
        tk.Label(
            self, text=APP_NAME,
            font=("Yu Gothic UI", FONT_SIZE_TITLE, "bold"),
            bg=COLOR_BG, fg="#1E293B",
        ).grid(row=1, column=0, pady=(0, 4))

        # 最終更新日時（row=2）
        last = db.get_last_updated()
        last_text = f"最終更新：{last}" if last else "最終更新：なし"
        self._last_label = tk.Label(
            self, text=last_text,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL),
            bg=COLOR_BG, fg="#64748B",
        )
        self._last_label.grid(row=2, column=0, pady=(0, 30))

        # ボタンフレーム（縦並び・中央寄せ）（row=3）
        btn_frame = tk.Frame(self, bg=COLOR_BG)
        btn_frame.grid(row=3, column=0)

        self._make_btn(btn_frame, "収入を入力する", COLOR_INCOME, self._open_income).pack(pady=10)
        self._make_btn(btn_frame, "支出を入力する", COLOR_EXPENSE, self._open_expense).pack(pady=10)
        self._make_btn(btn_frame, "履歴一覧を見る", COLOR_LIST, self._open_list).pack(pady=10)
        self._make_btn(btn_frame, "印刷・出力", "#7C3AED", self._open_print).pack(pady=10)

        # 終了ボタン（row=4、右端に固定）
        RoundedButton(
            self, text="終了",
            bg_color=COLOR_CANCEL,
            width=120, height=50,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL),
            command=self._quit,
        ).grid(row=4, column=0, sticky="e", padx=30, pady=(20, 0))

    def _make_btn(self, parent, text, color, command):
        return RoundedButton(
            parent, text=text,
            bg_color=color,
            width=230, height=54,
            font=("Yu Gothic UI", FONT_SIZE_LARGE, "bold"),
            command=command,
        )

    def refresh(self):
        """保存後などに最終更新日時を更新する"""
        last = db.get_last_updated()
        last_text = f"最終更新：{last}" if last else "最終更新：なし"
        self._last_label.config(text=last_text)

    # ─── 画面遷移 ────────────────────────────────────────────
    def _open_income(self):
        self.master.show_entry("収入金額")

    def _open_expense(self):
        self.master.show_entry("支払金額")

    def _open_list(self):
        self.master.show_list()

    def _open_print(self):
        self.master.show_print()

    def _quit(self):
        if messagebox.askyesno("終了確認", "アプリを終了しますか？", icon="question"):
            self.master.destroy()
