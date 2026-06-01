"""収入・支出入力画面（画面② / ③）共通"""

import tkinter as tk
from tkinter import messagebox
from tkcalendar import DateEntry
from datetime import date as dt_date
from app.config import (
    FONT_SIZE_LARGE, FONT_SIZE_NORMAL, BTN_HEIGHT,
    COLOR_BG, COLOR_SAVE, COLOR_CANCEL, COLOR_INCOME, COLOR_EXPENSE,
    COLOR_ERROR, CATEGORIES, TYPE_INCOME, TYPE_EXPENSE,
)
from app import database as db
from app.widgets import RoundedButton


class EntryScreen(tk.Frame):
    """
    type_  : TYPE_INCOME or TYPE_EXPENSE
    edit_id: 編集モード時に既存レコードの id を渡す（新規は None）
    """
    def __init__(self, master, type_, edit_id=None):
        super().__init__(master, bg=COLOR_BG)
        self.master = master
        self.type_ = type_
        self.edit_id = edit_id
        self._error_labels = {}
        self._build()
        if edit_id is not None:
            self._load_existing(edit_id)

    def _build(self):
        """
        行レイアウト（エラーラベルは入力欄と別行にして枠線の重なりを防ぐ）
        row=0  : 上部余白（weight=1）
        row=1  : タイトル
        row=2  : 日付
        row=3  : カテゴリ入力
        row=4  : カテゴリ エラーラベル（専用行）
        row=5  : 金額入力
        row=6  : 金額 エラーラベル（専用行）
        row=7  : メモ
        row=8  : 保存完了メッセージ（_show_save_message が使用）
        row=9  : ボタン
        row=10 : 下部余白（weight=1）
        """
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)    # 上部余白（伸縮）
        self.rowconfigure(10, weight=1)   # 下部余白（伸縮）
        # エラーラベル行は内容がないときに高さを最小化する
        self.rowconfigure(4, minsize=0)
        self.rowconfigure(6, minsize=0)

        # ── タイトル（row=1）────────────────────────────────────
        if self.edit_id is None:
            label_text = "収入を入力" if self.type_ == TYPE_INCOME else "支出を入力"
            title_color = COLOR_INCOME if self.type_ == TYPE_INCOME else COLOR_EXPENSE
        else:
            label_text = "記録を編集"
            title_color = "#7C3AED"

        tk.Label(
            self, text=label_text,
            font=("Yu Gothic UI", FONT_SIZE_LARGE + 4, "bold"),
            bg=COLOR_BG, fg=title_color,
        ).grid(row=1, column=0, columnspan=2, pady=(0, 20))

        # ── 日付（row=2）────────────────────────────────────────
        self._add_label(2, "日付")
        self.date_entry = DateEntry(
            self,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL),
            date_pattern="yyyy/mm/dd",
            locale="ja_JP",
            width=14,
            background="#2563EB", foreground="white",
            selectbackground="#1D4ED8",
        )
        self.date_entry.grid(row=2, column=1, sticky="w", padx=10, pady=6)
        self.date_entry.set_date(dt_date.today())

        # ── カテゴリ（row=3）・エラーラベル（row=4）─────────────
        self._add_label(3, "カテゴリ")
        cat_frame = tk.Frame(self, bg=COLOR_BG)
        cat_frame.grid(row=3, column=1, sticky="w", padx=10, pady=6)

        self.cat_var = tk.StringVar(value=CATEGORIES[0])
        self.cat_dropdown = tk.OptionMenu(
            cat_frame, self.cat_var, *CATEGORIES,
            command=self._on_category_change,
        )
        self.cat_dropdown.config(
            font=("Yu Gothic UI", FONT_SIZE_NORMAL),
            bg="white", activebackground="#E2E8F0",
            width=14, relief="solid",
        )
        self.cat_dropdown["menu"].config(font=("Yu Gothic UI", FONT_SIZE_NORMAL))
        self.cat_dropdown.pack(side="left")

        # 「その他」のとき有効になるテキストフィールド
        self.cat_other_var = tk.StringVar()
        self.cat_other_entry = tk.Entry(
            cat_frame, textvariable=self.cat_other_var,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL),
            width=16, state="disabled", relief="solid",
        )
        self.cat_other_entry.pack(side="left", padx=(8, 0))

        # カテゴリのエラーラベルを row=4（専用行）に配置
        self._add_error_label("category", 4)

        # ── 金額（row=5）・エラーラベル（row=6）─────────────────
        self._add_label(5, "金額（円）")
        self.amount_var = tk.StringVar()
        validate_cmd = self.register(self._validate_amount)
        self.amount_entry = tk.Entry(
            self, textvariable=self.amount_var,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL),
            width=16, relief="solid",
            validate="key",
            validatecommand=(validate_cmd, "%P"),
        )
        self.amount_entry.grid(row=5, column=1, sticky="w", padx=10, pady=6)

        # 金額のエラーラベルを row=6（専用行）に配置
        self._add_error_label("amount", 6)

        # ── メモ（row=7）────────────────────────────────────────
        self._add_label(7, "メモ（任意）")
        self.memo_var = tk.StringVar()
        self.memo_var.trace_add("write", self._limit_memo)
        self.memo_entry = tk.Entry(
            self, textvariable=self.memo_var,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL),
            width=32, relief="solid",
        )
        self.memo_entry.grid(row=7, column=1, sticky="w", padx=10, pady=6)

        # ── ボタン（row=9）──────────────────────────────────────
        # row=8 は _show_save_message が使用する
        btn_frame = tk.Frame(self, bg=COLOR_BG)
        btn_frame.grid(row=9, column=0, columnspan=2, pady=(20, 20))

        RoundedButton(
            btn_frame, text="保存",
            bg_color=COLOR_SAVE,
            width=170, height=50,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL, "bold"),
            command=self._save,
        ).pack(side="left", padx=20)

        RoundedButton(
            btn_frame, text="やめる",
            bg_color=COLOR_CANCEL,
            width=170, height=50,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL),
            command=self._cancel,
        ).pack(side="left", padx=20)

        # Enterキーで次項目へ移動
        self.date_entry.bind("<Return>", lambda e: self.cat_dropdown.focus_set())
        self.amount_entry.bind("<Return>", lambda e: self.memo_entry.focus_set())
        self.memo_entry.bind("<Return>", lambda e: self._save())

    # ─── ヘルパー ─────────────────────────────────────────────
    def _add_label(self, row, text):
        tk.Label(
            self, text=text,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL),
            bg=COLOR_BG, anchor="e",
        ).grid(row=row, column=0, sticky="e", padx=(20, 6), pady=6)

    def _add_error_label(self, key, row):
        """エラーラベルを専用の行（row）に配置し、key で管理する"""
        lbl = tk.Label(
            self, text="",
            font=("Yu Gothic UI", 12),
            bg=COLOR_BG, fg=COLOR_ERROR,
        )
        lbl.grid(row=row, column=1, sticky="w", padx=12, pady=(0, 2))
        self._error_labels[key] = lbl

    def _show_error(self, key, msg):
        if key in self._error_labels:
            self._error_labels[key].config(text=msg)

    def _clear_errors(self):
        for lbl in self._error_labels.values():
            lbl.config(text="")
        self.amount_entry.config(relief="solid", highlightthickness=0)
        self.cat_other_entry.config(relief="solid")

    def _on_category_change(self, value):
        """カテゴリが「その他」のときだけ手入力欄を有効化"""
        if value == "その他":
            self.cat_other_entry.config(state="normal")
            self.cat_other_entry.focus_set()
        else:
            self.cat_other_var.set("")
            self.cat_other_entry.config(state="disabled")

    def _validate_amount(self, value):
        """数字のみ・最大8桁に制限（入力中の検証）"""
        if value == "":
            return True
        return value.isdigit() and len(value) <= 8

    def _limit_memo(self, *_):
        """メモが100文字を超えたら切り詰める"""
        val = self.memo_var.get()
        if len(val) > 100:
            self.memo_var.set(val[:100])

    # ─── データ読み込み（編集モード） ────────────────────────
    def _load_existing(self, id_):
        row = db.get_transaction_by_id(id_)
        if not row:
            return
        self.type_ = row["type"]
        self.date_entry.set_date(row["date"])
        cat = row["category"]
        if cat in CATEGORIES:
            self.cat_var.set(cat)
            self._on_category_change(cat)
        else:
            self.cat_var.set("その他")
            self._on_category_change("その他")
            self.cat_other_var.set(cat)
        self.amount_var.set(str(row["amount"]))
        self.memo_var.set(row["memo"] or "")

    # ─── 保存・キャンセル ────────────────────────────────────
    def _save(self):
        """バリデーション → DB 保存 → メイン画面へ戻る"""
        self._clear_errors()
        ok = True

        # カテゴリ
        cat = self.cat_var.get()
        if cat == "その他":
            other = self.cat_other_var.get().strip()
            if not other:
                self._show_error("category", "カテゴリを入力してください")
                self.cat_other_entry.config(relief="solid", highlightbackground=COLOR_ERROR)
                ok = False
            else:
                cat = other
        elif not cat:
            self._show_error("category", "カテゴリを選択してください")
            ok = False

        # 金額
        amount_str = self.amount_var.get().strip()
        if not amount_str:
            self._show_error("amount", "金額を入力してください")
            self.amount_entry.config(relief="solid", highlightbackground=COLOR_ERROR,
                                     highlightthickness=2, highlightcolor=COLOR_ERROR)
            ok = False
        elif int(amount_str) <= 0:
            self._show_error("amount", "1円以上の金額を入力してください")
            ok = False

        if not ok:
            return

        date_str = self.date_entry.get_date().strftime("%Y-%m-%d")
        amount = int(amount_str)
        memo = self.memo_var.get().strip()

        try:
            if self.edit_id is None:
                db.insert_transaction(date_str, self.type_, cat, amount, memo)
            else:
                db.update_transaction(self.edit_id, date_str, self.type_, cat, amount, memo)
        except Exception as e:
            messagebox.showerror("エラー", f"データの保存に失敗しました。\nアプリを再起動してください。\n\n{e}")
            return

        self._show_save_message()

    def _show_save_message(self):
        """「保存しました」を2秒表示してメイン画面へ戻る（row=8 を使用）"""
        msg_lbl = tk.Label(
            self, text="保存しました",
            font=("Yu Gothic UI", FONT_SIZE_LARGE, "bold"),
            bg="#DCFCE7", fg="#166534",
            padx=20, pady=10,
        )
        msg_lbl.grid(row=8, column=0, columnspan=2, pady=10)
        self.after(2000, lambda: self.master.show_main())

    def _cancel(self):
        ans = messagebox.askyesno(
            "確認", "入力内容を破棄してメイン画面に戻りますか？",
            icon="question",
        )
        if ans:
            self.master.show_main()
