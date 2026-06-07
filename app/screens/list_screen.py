"""一覧・検索画面（画面④）"""

import tkinter as tk
from tkinter import ttk
from datetime import date as dt_date
from app.config import (
    FONT_SIZE_LARGE, FONT_SIZE_NORMAL,
    COLOR_BG, COLOR_CANCEL, COLOR_EXPENSE, COLOR_LIST, COLOR_HEADER,
    TYPE_INCOME, TYPE_EXPENSE,
)
from app import database as db
from app.widgets import RoundedButton, ask_yesno, show_error


class ListScreen(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=COLOR_BG)
        self.master = master
        self._build()
        self._load_data()

    def _build(self):
        """画面部品を配置する"""
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        # ── タイトル ──────────────────────────────────────────
        tk.Label(
            self, text="収支一覧",
            font=("Yu Gothic UI", FONT_SIZE_LARGE + 4, "bold"),
            bg=COLOR_BG, fg="#1E293B",
        ).grid(row=0, column=0, pady=(20, 10))

        # ── 絞り込みバー ──────────────────────────────────────
        filter_frame = tk.Frame(self, bg=COLOR_BG)
        filter_frame.grid(row=1, column=0, sticky="ew", padx=20, pady=(0, 8))

        tk.Label(filter_frame, text="年度：", font=("Yu Gothic UI", FONT_SIZE_NORMAL),
                 bg=COLOR_BG).pack(side="left")

        today = dt_date.today()
        current_fy = today.year if today.month >= 4 else today.year - 1
        fy_opts = ["すべて"] + [f"令和{y - 2018}年度" for y in range(current_fy, current_fy - 10, -1)]
        self.year_var = tk.StringVar(value="すべて")
        year_opt = tk.OptionMenu(filter_frame, self.year_var, *fy_opts,
                                 command=lambda _: self._load_data())
        year_opt.config(font=("Yu Gothic UI", FONT_SIZE_NORMAL), width=9, relief="solid")
        year_opt["menu"].config(font=("Yu Gothic UI", FONT_SIZE_NORMAL))
        year_opt.pack(side="left", padx=(0, 16))

        tk.Label(filter_frame, text="月：", font=("Yu Gothic UI", FONT_SIZE_NORMAL),
                 bg=COLOR_BG).pack(side="left")

        months = ["すべて"] + [f"{m}月" for m in range(1, 13)]
        self.month_var = tk.StringVar(value="すべて")
        month_opt = tk.OptionMenu(filter_frame, self.month_var, *months,
                                  command=lambda _: self._load_data())
        month_opt.config(font=("Yu Gothic UI", FONT_SIZE_NORMAL), width=6, relief="solid")
        month_opt["menu"].config(font=("Yu Gothic UI", FONT_SIZE_NORMAL))
        month_opt.pack(side="left")

        # ── テーブル ──────────────────────────────────────────
        table_frame = tk.Frame(self, bg=COLOR_BG)
        table_frame.grid(row=2, column=0, sticky="nsew", padx=20)
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)

        cols = ("date", "type", "category", "amount", "memo")
        col_labels = {"date": "日付", "type": "種別", "category": "カテゴリ",
                      "amount": "金額（円）", "memo": "メモ"}
        col_widths = {"date": 100, "type": 90, "category": 110, "amount": 100, "memo": 200}

        style = ttk.Style()
        style.configure("Treeview",
                         font=("Yu Gothic UI", FONT_SIZE_NORMAL - 2),
                         rowheight=36)
        style.configure("Treeview.Heading",
                         font=("Yu Gothic UI", FONT_SIZE_NORMAL - 2, "bold"))

        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings",
                                  selectmode="browse")
        for c in cols:
            self.tree.heading(c, text=col_labels[c])
            self.tree.column(c, width=col_widths[c], anchor="center")

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        # ── 合計 ──────────────────────────────────────────────
        self.total_label = tk.Label(
            self, text="",
            font=("Yu Gothic UI", FONT_SIZE_NORMAL, "bold"),
            bg=COLOR_BG, anchor="e",
        )
        self.total_label.grid(row=3, column=0, sticky="e", padx=20, pady=4)

        # ── 操作ボタン ────────────────────────────────────────
        btn_frame = tk.Frame(self, bg=COLOR_BG)
        btn_frame.grid(row=4, column=0, pady=(6, 16))

        self.edit_btn = RoundedButton(
            btn_frame, text="選択した行を編集",
            bg_color=COLOR_LIST,
            width=185, height=50,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL),
            state="disabled",
            command=self._edit_selected,
        )
        self.edit_btn.pack(side="left", padx=10)

        self.del_btn = RoundedButton(
            btn_frame, text="選択した行を削除",
            bg_color=COLOR_EXPENSE,
            width=185, height=50,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL),
            state="disabled",
            command=self._delete_selected,
        )
        self.del_btn.pack(side="left", padx=10)

        RoundedButton(
            btn_frame, text="印刷プレビュー",
            bg_color="#7C3AED",
            width=160, height=50,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL),
            command=lambda: self.master.show_print(),
        ).pack(side="left", padx=10)

        RoundedButton(
            btn_frame, text="戻る",
            bg_color=COLOR_CANCEL,
            width=110, height=50,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL),
            command=lambda: self.master.show_main(),
        ).pack(side="left", padx=10)

    # ─── データ読み込み ───────────────────────────────────────
    def _load_data(self):
        """フィルター条件に従ってデータを再描画する"""
        fy_str = self.year_var.get()
        month = self.month_var.get()
        fiscal_year_val = None
        if fy_str != "すべて":
            reiwa = int(fy_str.replace("令和", "").replace("年度", ""))
            fiscal_year_val = reiwa + 2018
        month_val = None if month == "すべて" else month.replace("月", "")

        rows = db.get_transactions(fiscal_year=fiscal_year_val, month=month_val)

        # テーブルを一度クリア
        for item in self.tree.get_children():
            self.tree.delete(item)

        total_income = 0
        total_expense = 0
        for r in rows:
            sign = "＋" if r["type"] == TYPE_INCOME else "－"
            self.tree.insert("", "end", iid=str(r["id"]), values=(
                r["date"],
                r["type"],
                r["category"],
                f'{r["amount"]:,}',
                r["memo"] or "",
            ))
            if r["type"] == TYPE_INCOME:
                total_income += r["amount"]
            else:
                total_expense += r["amount"]

        balance = total_income - total_expense
        sign = "+" if balance >= 0 else ""
        self.total_label.config(
            text=f"収入合計：{total_income:,}円　支払合計：{total_expense:,}円　差引残高：{sign}{balance:,}円"
        )
        self.edit_btn.config(state="disabled")
        self.del_btn.config(state="disabled")

    def _on_select(self, _event):
        """行を選択したとき編集・削除ボタンを有効化する"""
        if self.tree.selection():
            self.edit_btn.config(state="normal")
            self.del_btn.config(state="normal")

    # ─── 編集 ────────────────────────────────────────────────
    def _edit_selected(self):
        sel = self.tree.selection()
        if not sel:
            return
        record_id = int(sel[0])
        self.master.show_entry_edit(record_id)

    # ─── 削除 ────────────────────────────────────────────────
    def _delete_selected(self):
        sel = self.tree.selection()
        if not sel:
            return
        record_id = int(sel[0])
        ans = ask_yesno(
            self, "削除確認",
            "削除しますか？\nこの操作は取り消せません。",
            icon="warning",
        )
        if ans:
            try:
                db.delete_transaction(record_id)
                self._load_data()
            except Exception as e:
                show_error(self, "エラー", f"削除に失敗しました。\n\n{e}")
