"""印刷プレビュー画面（画面⑤）"""

import tkinter as tk
from tkinter import ttk, filedialog
import os
from datetime import date as dt_date
from app.config import (
    FONT_SIZE_LARGE, FONT_SIZE_NORMAL,
    COLOR_BG, COLOR_CANCEL, COLOR_SAVE, TYPE_INCOME, TYPE_EXPENSE,
)
from app import database as db
from app.widgets import RoundedButton, show_info, show_error


class PreviewWindow(tk.Toplevel):
    """
    A4 印刷プレビューウィンドウ（モーダル）。
    Canvas に A4 白紙・表データを描画し、確認後にコールバックを実行する。
    """

    _S = 0.85          # 表示スケール（A4ポイント → スクリーンpx）
    _A4_W = 595        # A4 幅（ポイント）
    _A4_H = 842        # A4 高さ（ポイント）
    _MARGIN = 36       # 余白（ポイント）
    # 列幅（ポイント）── 6列：年月日 / 摘 / 要 / 収入 / 支払 / 差引残高
    _COL_W   = [68, 68, 139, 72, 72, 76]   # 合計 495pt
    _HEADERS = ["年月日", "摘", "要", "収入金額", "支払金額", "差引残高"]

    def __init__(self, parent, rows, year_label, confirm_label, confirm_cb):
        super().__init__(parent)
        self.title("A4 印刷プレビュー")
        self.configure(bg=COLOR_BG)
        self.resizable(False, False)
        self.grab_set()   # モーダル（背面を操作不可にする）

        self._rows = rows
        self._year = year_label
        self._confirm_label = confirm_label
        self._confirm_cb = confirm_cb

        self._build()
        self._render()
        self._center()

    # ── ユーティリティ ──────────────────────────────────────────
    def _px(self, pt):
        """A4 ポイント値をスクリーン px に変換する"""
        return int(pt * self._S)

    def _center(self):
        """ウィンドウを画面中央に配置する"""
        self.update_idletasks()
        sw = self.winfo_screenwidth()
        sh = self.winfo_screenheight()
        w = self.winfo_reqwidth()
        h = self.winfo_reqheight()
        self.geometry(f"+{(sw - w) // 2}+{(sh - h) // 2}")

    # ── UI 構築 ────────────────────────────────────────────────
    def _build(self):
        pw = self._px(self._A4_W)   # ページ幅(px)
        MAX_H = 640                 # キャンバス表示高さ上限

        # グレー背景（印刷プレビュー風）
        bg = tk.Frame(self, bg="#707070", padx=14, pady=14)
        bg.pack(fill="both", expand=True)

        # スクロール可能な Canvas
        self._cv = tk.Canvas(
            bg, width=pw + 18, height=MAX_H,
            bg="#707070", highlightthickness=0,
        )
        vsb = ttk.Scrollbar(bg, orient="vertical", command=self._cv.yview)
        self._cv.configure(yscrollcommand=vsb.set)
        self._cv.pack(side="left")
        vsb.pack(side="left", fill="y")

        # マウスホイールでスクロール
        self._cv.bind(
            "<MouseWheel>",
            lambda e: self._cv.yview_scroll(-(e.delta // 120), "units"),
        )

        # ボタンエリア
        bf = tk.Frame(self, bg=COLOR_BG)
        bf.pack(fill="x", padx=16, pady=(8, 14))

        btn_color = "#7C3AED" if "印刷" in self._confirm_label else COLOR_SAVE
        RoundedButton(
            bf, text=self._confirm_label,
            bg_color=btn_color,
            width=190, height=48,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL, "bold"),
            command=self._on_confirm,
        ).pack(side="left", padx=(0, 12))

        RoundedButton(
            bf, text="閉じる",
            bg_color=COLOR_CANCEL,
            width=110, height=48,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL),
            command=self.destroy,
        ).pack(side="left")

    # ── A4 ページ描画 ──────────────────────────────────────────
    def _render(self):
        """Canvas に A4 白紙＋表データを描画する"""
        cv = self._cv
        pw = self._px(self._A4_W)
        m  = self._px(self._MARGIN)

        # 列幅(px)・表幅
        col_ws = [self._px(w) for w in self._COL_W]
        tbl_w  = sum(col_ws)

        # 各パーツの高さ(px)
        TITLE_H = 44
        SEP     = 10
        HEAD_H  = 26
        ROW_H   = 20
        FOOT_H  = 24   # 小計・繰越行の高さ

        # ページ総高さ（フッター3行：合計・繰越・検算）
        content_h = m + TITLE_H + SEP + HEAD_H + len(self._rows) * ROW_H + 3 * FOOT_H + m
        page_h = max(self._px(self._A4_H), content_h)

        OX, OY = 8, 8   # ページ左上オフセット（影のぶん）

        # スクロール領域を設定
        cv.configure(scrollregion=(0, 0, pw + OX + 10, page_h + OY + 10))

        # ── 影 ・ 白紙 ───────────────────────────────────────────
        cv.create_rectangle(OX + 5, OY + 5, OX + pw + 5, OY + page_h + 5,
                            fill="#444444", outline="")
        cv.create_rectangle(OX, OY, OX + pw, OY + page_h,
                            fill="white", outline="#BBBBBB", width=1)

        # ── A4 ページ区切り線（赤破線）──────────────────────────
        a4h = self._px(self._A4_H)
        pg  = 1
        while OY + a4h * pg < OY + page_h:
            yy = OY + a4h * pg
            cv.create_line(OX, yy, OX + pw, yy,
                           dash=(8, 4), fill="#EF4444", width=1)
            cv.create_text(OX + pw - 4, yy - 4,
                           text=f"◀ {pg}ページ目の終わり",
                           font=("Yu Gothic UI", 8), fill="#EF4444", anchor="e")
            pg += 1

        # ── タイトル（令和表記）──────────────────────────────────
        ty = OY + m
        year_int  = int(self._year) if self._year.isdigit() else 0
        year_text = f"令和{year_int - 2018}" if year_int >= 2019 else self._year
        cv.create_text(OX + pw // 2, ty + TITLE_H // 2,
                       text=f"{year_text}年度　収支一覧",
                       font=("Yu Gothic UI", 14, "bold"),
                       fill="#1E293B", anchor="center")
        ty += TITLE_H + SEP

        # ── テーブル ヘッダー（摘と要の境界線なし）─────────────────
        TX = OX + m   # テーブル左端
        cv.create_rectangle(TX, ty, TX + tbl_w, ty + HEAD_H,
                            fill="#E2E8F0", outline="")
        x = TX
        for j, (header, cw) in enumerate(zip(self._HEADERS, col_ws)):
            cv.create_text(x + cw // 2, ty + HEAD_H // 2,
                           text=header,
                           font=("Yu Gothic UI", 10, "bold"),
                           fill="#1E293B", anchor="center")
            if j != 2:  # 摘(col1)と要(col2)の境界線は描かない
                cv.create_line(x, ty, x, ty + HEAD_H, fill="#AAAAAA")
            x += cw
        cv.create_line(x, ty, x, ty + HEAD_H, fill="#AAAAAA")
        cv.create_line(TX, ty,          TX + tbl_w, ty,          fill="#AAAAAA")
        cv.create_line(TX, ty + HEAD_H, TX + tbl_w, ty + HEAD_H, fill="#AAAAAA")
        ty += HEAD_H

        # ── テーブル データ行（6列：年月日・摘・要・収入・支払・差引残高）───
        BG = ["#FFFFFF", "#F8FAFC"]
        PAD = 4
        for i, row in enumerate(self._rows):
            cv.create_rectangle(TX, ty, TX + tbl_w, ty + ROW_H,
                                fill=BG[i % 2], outline="")
            cat = row.get("category", "")
            det = row.get("detail", "")
            if len(det) > 16:
                det = det[:15] + "…"
            # 日付を月/日のみに変換（YYYY-MM-DD → M/DD）
            d = row["date"].split("-")
            month_day = f"{int(d[1])}/{int(d[2])}" if len(d) == 3 else row["date"]
            values  = [month_day, cat, det,
                       f'{row["income"]:,}'  if row["income"]  else "",
                       f'{row["expense"]:,}' if row["expense"] else "",
                       f'{row["balance"]:,}']
            anchors = ["w", "w", "w", "e", "e", "e"]

            x = TX
            for j, (val, cw, anc) in enumerate(zip(values, col_ws, anchors)):
                if val:
                    tx_pos = (x + PAD) if anc == "w" else (x + cw - PAD)
                    cv.create_text(tx_pos, ty + ROW_H // 2,
                                   text=val, font=("Yu Gothic UI", 9),
                                   fill="#1E293B", anchor=anc)
                if j != 2:  # 摘(col1)と要(col2)の境界線は描かない
                    cv.create_line(x, ty, x, ty + ROW_H, fill="#DDDDDD")
                x += cw
            cv.create_line(x,  ty, x,  ty + ROW_H, fill="#DDDDDD")
            cv.create_line(TX, ty + ROW_H, TX + tbl_w, ty + ROW_H, fill="#DDDDDD")
            ty += ROW_H

        # ── フッター（合計・繰越・検算）────────────────────────────
        total_income  = sum(r["income"]  for r in self._rows)
        total_expense = sum(r["expense"] for r in self._rows)
        final_balance = self._rows[-1]["balance"] if self._rows else 0
        # 列インデックス: 0=日付, 1=摘, 2=要, 3=収入, 4=支払, 5=差引残高
        anchors6 = ["w", "w", "w", "e", "e", "e"]

        def _draw_foot_row(row_vals, bg, text_color):
            nonlocal ty
            cv.create_rectangle(TX, ty, TX + tbl_w, ty + FOOT_H, fill=bg, outline="")
            x = TX
            for j, (val, cw, anc) in enumerate(zip(row_vals, col_ws, anchors6)):
                if val:
                    tx_pos = (x + PAD) if anc == "w" else (x + cw - PAD)
                    cv.create_text(tx_pos, ty + FOOT_H // 2, text=val,
                                   font=("Yu Gothic UI", 9, "bold"),
                                   fill=text_color, anchor=anc)
                if j != 2:  # 摘(col1)と要(col2)の境界線は描かない
                    cv.create_line(x, ty, x, ty + FOOT_H, fill="#AAAAAA")
                x += cw
            cv.create_line(x, ty, x, ty + FOOT_H, fill="#AAAAAA")
            cv.create_line(TX, ty + FOOT_H, TX + tbl_w, ty + FOOT_H, fill="#AAAAAA")
            ty += FOOT_H

        # 区切り線（太め）
        cv.create_line(TX, ty, TX + tbl_w, ty, fill="#333333", width=2)

        # 合計行
        _draw_foot_row(
            ["", "", "（合　計）",
             f'{total_income:,}', f'{total_expense:,}', ""],
            "#DBEAFE", "#1E40AF",
        )
        # 次年度へ繰越行
        _draw_foot_row(
            ["", "次年度へ繰越", "",
             "", f'{final_balance:,}', ""],
            "#DCFCE7", "#166534",
        )
        # 検算行（収入合計 ＝ 支払合計 ＋ 繰越 を確認する行）
        cv.create_line(TX, ty, TX + tbl_w, ty, fill="#666666", width=1)
        _draw_foot_row(
            ["", "", "",
             f'{total_income:,}', f'{total_income:,}', ""],
            "#F1F5F9", "#374151",
        )
        # 最終二重線
        cv.create_line(TX, ty - 1, TX + tbl_w, ty - 1, fill="#666666", width=2)
        cv.create_line(TX, ty + 2, TX + tbl_w, ty + 2, fill="#666666", width=1)

    # ── 確認ボタン ─────────────────────────────────────────────
    def _on_confirm(self):
        """プレビューを閉じてからコールバック（印刷 or PDF保存）を実行する"""
        self.destroy()
        self._confirm_cb()


class PrintScreen(tk.Frame):
    def __init__(self, master):
        super().__init__(master, bg=COLOR_BG)
        self.master = master
        self._rows = []
        self._build()
        self._load_data()

    def _build(self):
        """画面部品を配置する"""
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        # ── タイトル ──────────────────────────────────────────
        tk.Label(
            self, text="印刷プレビュー",
            font=("Yu Gothic UI", FONT_SIZE_LARGE + 4, "bold"),
            bg=COLOR_BG, fg="#1E293B",
        ).grid(row=0, column=0, pady=(20, 10))

        # ── 年度フィルター ────────────────────────────────────
        filter_frame = tk.Frame(self, bg=COLOR_BG)
        filter_frame.grid(row=1, column=0, pady=(0, 8))

        tk.Label(filter_frame, text="年度：",
                 font=("Yu Gothic UI", FONT_SIZE_NORMAL), bg=COLOR_BG).pack(side="left")

        current_year = dt_date.today().year
        years = ["すべて"] + [str(y) for y in range(current_year, current_year - 10, -1)]
        self.year_var = tk.StringVar(value=str(current_year))
        year_opt = tk.OptionMenu(filter_frame, self.year_var, *years,
                                 command=lambda _: self._load_data())
        year_opt.config(font=("Yu Gothic UI", FONT_SIZE_NORMAL), width=8, relief="solid")
        year_opt["menu"].config(font=("Yu Gothic UI", FONT_SIZE_NORMAL))
        year_opt.pack(side="left", padx=(0, 20))

        # ── プレビューテーブル ────────────────────────────────
        table_frame = tk.Frame(self, bg=COLOR_BG)
        table_frame.grid(row=2, column=0, sticky="nsew", padx=20)
        table_frame.columnconfigure(0, weight=1)
        table_frame.rowconfigure(0, weight=1)

        cols = ("date", "summary", "income", "expense", "balance")
        col_labels = {
            "date": "年月日",
            "summary": "摘要",
            "income": "収入金額",
            "expense": "支払金額",
            "balance": "差引残高",
        }
        col_widths = {"date": 100, "summary": 220, "income": 110, "expense": 110, "balance": 120}

        style = ttk.Style()
        style.configure("Print.Treeview",
                         font=("Yu Gothic UI", FONT_SIZE_NORMAL - 2),
                         rowheight=34)
        style.configure("Print.Treeview.Heading",
                         font=("Yu Gothic UI", FONT_SIZE_NORMAL - 2, "bold"))

        self.tree = ttk.Treeview(table_frame, columns=cols, show="headings",
                                  selectmode="none", style="Print.Treeview")
        for c in cols:
            self.tree.heading(c, text=col_labels[c])
            anchor = "e" if c in ("income", "expense", "balance") else "w"
            self.tree.column(c, width=col_widths[c], anchor=anchor)

        vsb = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        # 合計行
        self.total_label = tk.Label(
            self, text="",
            font=("Yu Gothic UI", FONT_SIZE_NORMAL, "bold"),
            bg=COLOR_BG, anchor="e",
        )
        self.total_label.grid(row=3, column=0, sticky="e", padx=20, pady=4)

        # ── ボタン ────────────────────────────────────────────
        btn_frame = tk.Frame(self, bg=COLOR_BG)
        btn_frame.grid(row=4, column=0, pady=(6, 16))

        RoundedButton(
            btn_frame, text="印刷",
            bg_color="#7C3AED",
            width=120, height=50,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL, "bold"),
            command=self._print,
        ).pack(side="left", padx=10)

        RoundedButton(
            btn_frame, text="PDF 出力",
            bg_color=COLOR_SAVE,
            width=130, height=50,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL),
            command=self._export_pdf,
        ).pack(side="left", padx=10)

        RoundedButton(
            btn_frame, text="Excel 出力",
            bg_color="#16A34A",
            width=140, height=50,
            font=("Yu Gothic UI", FONT_SIZE_NORMAL),
            command=self._export_excel,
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
        year = self.year_var.get()
        year_val = None if year == "すべて" else year
        raw = db.get_transactions(year=year_val)

        # 古い順に並べ替えて差引残高を計算
        raw = sorted(raw, key=lambda r: (r["date"], r["id"]))
        balance = 0
        self._rows = []
        for r in raw:
            if r["type"] == TYPE_INCOME:
                income = r["amount"]
                expense = 0
            else:
                income = 0
                expense = r["amount"]
            balance += income - expense
            summary = r["category"]
            if r["memo"]:
                summary += "　" + r["memo"]
            self._rows.append({
                "date":     r["date"],
                "summary":  summary,
                "category": r["category"],    # 摘（カテゴリ）
                "detail":   r["memo"] or "",  # 要（詳細）
                "income":   income,
                "expense":  expense,
                "balance":  balance,
            })

        for item in self.tree.get_children():
            self.tree.delete(item)

        total_income = 0
        total_expense = 0
        for row in self._rows:
            total_income += row["income"]
            total_expense += row["expense"]
            self.tree.insert("", "end", values=(
                row["date"],
                row["summary"],
                f'{row["income"]:,}' if row["income"] else "",
                f'{row["expense"]:,}' if row["expense"] else "",
                f'{row["balance"]:,}',
            ))

        final_balance = total_income - total_expense
        sign = "+" if final_balance >= 0 else ""
        self.total_label.config(
            text=f"収入合計：{total_income:,}円　支払合計：{total_expense:,}円　差引残高：{sign}{final_balance:,}円"
        )

    # ─── 印刷 ────────────────────────────────────────────────
    def _print(self):
        """A4 プレビューを開き、確認後に印刷する"""
        PreviewWindow(
            self, self._rows, self.year_var.get(),
            confirm_label="印刷する",
            confirm_cb=self._do_print,
        )

    def _do_print(self):
        """
        プレビュー確認後の実際の印刷処理。
        3段階のフォールバックで対応する。
          ① print 動詞で印刷ダイアログを開く（PDF ビューアが対応している場合）
          ② 失敗したら PDF ビューアで開く（手動で印刷してもらう）
          ③ 全て失敗したら「PDF として保存」を案内する
        """
        import tempfile

        # 一時ファイルに PDF を生成
        fd,tmp = tempfile.mkstemp(suffix=".pdf")
        os.close(fd)
        try:
            self._write_pdf(tmp)
        except Exception as e:
            show_error(self, "エラー",
                       f"PDF の生成に失敗しました。\nアプリを再起動してください。\n\n{e}")
            return

        # ① print 動詞で印刷ダイアログを開く
        try:
            os.startfile(tmp, "print")
            return
        except OSError as e:
            if getattr(e, "winerror", None) != 1155:
                # 1155 以外の予期しないエラーはそのまま案内
                show_error(self, "印刷エラー",
                           "印刷中にエラーが発生しました。\n\n"
                           "【代替方法】「PDF として保存」ボタンで PDF を保存してから\n"
                           "印刷してください。\n\n"
                           f"エラー詳細: {e}")
                return
            # WinError 1155 → ② へ進む

        # ② PDF を既定アプリで開いてユーザーに手動印刷を依頼
        try:
            os.startfile(tmp)
            show_info(self, "PDF を開きました",
                      "PDF ビューアが開きました。\n\n"
                      "開いたアプリの「ファイル → 印刷」から印刷してください。")
            return
        except Exception:
            pass

        # ③ 全て失敗した場合
        show_error(self, "印刷エラー",
                   "お使いの PC で直接印刷できませんでした。\n\n"
                   "【代替方法】\n"
                   "「PDF として保存」ボタンで PDF ファイルを保存してから\n"
                   "印刷してください。")

    # ─── PDF 出力 ─────────────────────────────────────────────
    def _export_pdf(self):
        """A4 プレビューを開き、確認後に PDF を保存する"""
        PreviewWindow(
            self, self._rows, self.year_var.get(),
            confirm_label="PDF として保存",
            confirm_cb=self._do_export_pdf,
        )

    def _do_export_pdf(self):
        """プレビュー確認後の実際の PDF 保存処理"""
        path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF ファイル", "*.pdf")],
            initialfile=f"会計_{self.year_var.get()}.pdf",
        )
        if not path:
            return
        try:
            self._write_pdf(path)
            show_info(self, "完了", f"PDF を保存しました。\n{path}")
        except Exception as e:
            show_error(self, "エラー", f"PDF の保存に失敗しました。\n\n{e}")

    def _write_pdf(self, path):
        """reportlab で A4 縦の貸借対照表 PDF を生成する"""
        from reportlab.lib.pagesizes import A4
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.cidfonts import UnicodeCIDFont

        # 日本語フォントを登録
        pdfmetrics.registerFont(UnicodeCIDFont("HeiseiMin-W3"))
        font_name = "HeiseiMin-W3"

        doc = SimpleDocTemplate(
            path, pagesize=A4,
            leftMargin=30, rightMargin=30, topMargin=30, bottomMargin=30,
        )
        styles = getSampleStyleSheet()
        jp_style = ParagraphStyle("jp", fontName=font_name, fontSize=10, leading=14)
        title_style = ParagraphStyle("title", fontName=font_name, fontSize=14, leading=20,
                                     alignment=1)

        # タイトル（令和表記）
        year_str = self.year_var.get()
        if year_str.isdigit() and int(year_str) >= 2019:
            title_text = f"令和{int(year_str) - 2018}年度　収支一覧"
        else:
            title_text = f"{year_str}年度　収支一覧"

        story = [
            Paragraph(title_text, title_style),
            Spacer(1, 12),
        ]

        # 6列ヘッダー
        header = ["年月日", "摘", "要", "収入金額", "支払金額", "差引残高"]
        data = [header]
        for row in self._rows:
            # 日付を月/日のみに変換（YYYY-MM-DD → M/DD）
            d = row["date"].split("-")
            month_day = f"{int(d[1])}/{int(d[2])}" if len(d) == 3 else row["date"]
            data.append([
                month_day,
                row.get("category", ""),
                row.get("detail", ""),
                f'{row["income"]:,}'  if row["income"]  else "",
                f'{row["expense"]:,}' if row["expense"] else "",
                f'{row["balance"]:,}',
            ])

        # フッター3行（合計・繰越・検算）
        total_income  = sum(r["income"]  for r in self._rows)
        total_expense = sum(r["expense"] for r in self._rows)
        final_balance = self._rows[-1]["balance"] if self._rows else 0
        subtotal_idx  = len(data)
        data.append(["", "", "（合　計）",
                     f'{total_income:,}', f'{total_expense:,}', ""])
        carryover_idx = len(data)
        data.append(["", "次年度へ繰越", "",
                     "", f'{final_balance:,}', ""])
        verify_idx = len(data)
        data.append(["", "", "",
                     f'{total_income:,}', f'{total_income:,}', ""])

        # 列幅（6列・A4幅535pt に収まるよう設定）
        col_widths_pt = [65, 65, 135, 70, 70, 75]   # 合計 480pt
        table = Table(data, colWidths=col_widths_pt, repeatRows=1)
        table.setStyle(TableStyle([
            ("FONTNAME",    (0, 0), (-1, -1), font_name),
            ("FONTSIZE",    (0, 0), (-1, -1), 9),
            # ヘッダー行
            ("BACKGROUND",  (0, 0), (-1, 0),  colors.HexColor("#E2E8F0")),
            ("TEXTCOLOR",   (0, 0), (-1, 0),  colors.black),
            # 列アライメント
            ("ALIGN",       (3, 0), (-1, -1), "RIGHT"),   # 収入・支払・残高
            ("ALIGN",       (0, 0), (2, -1),  "LEFT"),    # 日付・摘・要
            ("GRID",        (0, 0), (-1, -1), 0.5, colors.grey),
            # 摘(col1)と要(col2)の境界線を白で上書きして消す
            ("LINEAFTER",   (1, 0), (1, -1), 0.5, colors.white),
            # データ行の交互背景
            ("ROWBACKGROUNDS", (0, 1), (-1, subtotal_idx - 1),
             [colors.white, colors.HexColor("#F8FAFC")]),
            ("TOPPADDING",    (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            # 合計行
            ("BACKGROUND",  (0, subtotal_idx), (-1, subtotal_idx),
             colors.HexColor("#DBEAFE")),
            ("LINEABOVE",   (0, subtotal_idx), (-1, subtotal_idx),
             1.5, colors.HexColor("#333333")),
            # 繰越行（摘+要をスパン）
            ("SPAN",        (1, carryover_idx), (2, carryover_idx)),
            ("BACKGROUND",  (0, carryover_idx), (-1, carryover_idx),
             colors.HexColor("#DCFCE7")),
            # 検算行
            ("BACKGROUND",  (0, verify_idx), (-1, verify_idx),
             colors.HexColor("#F1F5F9")),
            ("LINEABOVE",   (0, verify_idx), (-1, verify_idx),
             0.5, colors.HexColor("#666666")),
            ("LINEBELOW",   (0, verify_idx), (-1, verify_idx),
             1.5, colors.HexColor("#333333")),
        ]))
        story.append(table)
        doc.build(story)

    # ─── Excel 出力 ───────────────────────────────────────────
    def _export_excel(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel ファイル", "*.xlsx")],
            initialfile=f"会計_{self.year_var.get()}.xlsx",
        )
        if not path:
            return
        try:
            self._write_excel(path)
            show_info(self, "完了", f"Excel ファイルを保存しました。\n{path}")
        except Exception as e:
            show_error(self, "エラー", f"Excel の保存に失敗しました。\n\n{e}")

    def _write_excel(self, path):
        """openpyxl で A4 印刷設定付きの Excel を生成する"""
        import openpyxl
        from openpyxl.styles import Font, Alignment, PatternFill, Border, Side, numbers
        from openpyxl.utils import get_column_letter

        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "収支一覧"

        # 印刷設定（A4 縦）
        ws.page_setup.paperSize = ws.PAPERSIZE_A4
        ws.page_setup.orientation = ws.ORIENTATION_PORTRAIT
        ws.page_setup.fitToPage = True
        ws.page_setup.fitToWidth = 1
        ws.page_setup.fitToHeight = 0

        # タイトル（令和表記・6列分セル結合）
        year_str = self.year_var.get()
        if year_str.isdigit() and int(year_str) >= 2019:
            title_text = f"令和{int(year_str) - 2018}年度　収支一覧"
        else:
            title_text = f"{year_str}年度　収支一覧"

        ws.merge_cells("A1:F1")
        title_cell = ws["A1"]
        title_cell.value = title_text
        title_cell.font = Font(name="游明朝", size=14, bold=True)
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 28

        # 6列ヘッダー
        headers = ["年月日", "摘", "要", "収入金額", "支払金額", "差引残高"]
        header_fill = PatternFill(fill_type="solid", fgColor="E2E8F0")
        thin   = Side(border_style="thin",  color="AAAAAA")
        no_side = Side(border_style=None)
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        # 摘(col B)：右側の境界線なし、要(col C)：左側の境界線なし
        border_b = Border(left=thin, right=no_side, top=thin, bottom=thin)
        border_c = Border(left=no_side, right=thin, top=thin, bottom=thin)

        for col_idx, h in enumerate(headers, 1):
            cell = ws.cell(row=2, column=col_idx, value=h)
            cell.font = Font(name="游明朝", size=10, bold=True)
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = border_b if col_idx == 2 else (border_c if col_idx == 3 else border)
        ws.row_dimensions[2].height = 20

        # データ行（6列）
        fills = [PatternFill(fill_type="solid", fgColor="FFFFFF"),
                 PatternFill(fill_type="solid", fgColor="F8FAFC")]
        for i, row in enumerate(self._rows):
            r = i + 3
            # 日付を月/日のみに変換
            d = row["date"].split("-")
            month_day = f"{int(d[1])}/{int(d[2])}" if len(d) == 3 else row["date"]
            cells = [
                (month_day,                                      "left"),
                (row.get("category", ""),                        "left"),
                (row.get("detail", ""),                          "left"),
                (row["income"]  if row["income"]  else None,    "right"),
                (row["expense"] if row["expense"] else None,    "right"),
                (row["balance"],                                 "right"),
            ]
            for col_idx, (val, align) in enumerate(cells, 1):
                cell = ws.cell(row=r, column=col_idx, value=val)
                cell.font = Font(name="游明朝", size=10)
                cell.alignment = Alignment(horizontal=align, vertical="center")
                cell.fill = fills[i % 2]
                cell.border = border_b if col_idx == 2 else (border_c if col_idx == 3 else border)
                if col_idx >= 4 and val is not None:
                    cell.number_format = "#,##0"
            ws.row_dimensions[r].height = 18

        # フッター3行（合計・繰越・検算）
        total_income  = sum(r["income"]  for r in self._rows)
        total_expense = sum(r["expense"] for r in self._rows)
        final_balance = self._rows[-1]["balance"] if self._rows else 0

        r_sub    = len(self._rows) + 3   # 合計行
        r_carry  = r_sub + 1             # 繰越行
        r_verify = r_carry + 1           # 検算行

        sub_fill    = PatternFill(fill_type="solid", fgColor="DBEAFE")
        carry_fill  = PatternFill(fill_type="solid", fgColor="DCFCE7")
        verify_fill = PatternFill(fill_type="solid", fgColor="F1F5F9")
        thick   = Side(border_style="medium", color="333333")
        mid     = Side(border_style="medium", color="666666")
        sub_top_border   = Border(left=thin, right=thin, top=thick, bottom=thin)
        carry_border     = Border(left=thin, right=thin, top=thin,  bottom=thin)
        verify_bot_border = Border(left=thin, right=thin, top=mid,  bottom=thick)

        # 合計行
        sub_data = [("", "left"), ("", "left"), ("（合　計）", "left"),
                    (total_income, "right"), (total_expense, "right"), (None, "right")]
        for col_idx, (val, align) in enumerate(sub_data, 1):
            cell = ws.cell(row=r_sub, column=col_idx, value=val)
            cell.font = Font(name="游明朝", size=10, bold=True)
            cell.alignment = Alignment(horizontal=align, vertical="center")
            cell.fill = sub_fill
            cell.border = sub_top_border
            if col_idx >= 4 and val is not None:
                cell.number_format = "#,##0"
        ws.row_dimensions[r_sub].height = 20

        # 繰越行（摘+要をセル結合して「次年度へ繰越」）
        ws.merge_cells(f"B{r_carry}:C{r_carry}")
        carry_data = [("", "left"), ("次年度へ繰越", "center"), None,
                      (None, "right"), (final_balance, "right"), (None, "right")]
        ci = 1
        for item in carry_data:
            if item is None:   # 結合済みセルはスキップ
                ci += 1
                continue
            val, align = item
            cell = ws.cell(row=r_carry, column=ci, value=val)
            cell.font = Font(name="游明朝", size=10, bold=True)
            cell.alignment = Alignment(horizontal=align, vertical="center")
            cell.fill = carry_fill
            cell.border = carry_border
            if ci >= 4 and val is not None:
                cell.number_format = "#,##0"
            ci += 1
        ws.row_dimensions[r_carry].height = 20

        # 検算行（収入合計 ＝ 支払合計 ＋ 繰越）
        verify_data = [("", "left"), ("", "left"), ("", "left"),
                       (total_income, "right"), (total_income, "right"), (None, "right")]
        for col_idx, (val, align) in enumerate(verify_data, 1):
            cell = ws.cell(row=r_verify, column=col_idx, value=val)
            cell.font = Font(name="游明朝", size=10, bold=True)
            cell.alignment = Alignment(horizontal=align, vertical="center")
            cell.fill = verify_fill
            cell.border = verify_bot_border
            if col_idx >= 4 and val is not None:
                cell.number_format = "#,##0"
        ws.row_dimensions[r_verify].height = 20

        # 列幅（6列）
        col_widths_excel = [11, 10, 22, 12, 12, 13]
        for col_idx, w in enumerate(col_widths_excel, 1):
            ws.column_dimensions[get_column_letter(col_idx)].width = w

        # 余白（cm→inch換算）
        ws.page_margins.left = 0.5 / 2.54
        ws.page_margins.right = 0.5 / 2.54
        ws.page_margins.top = 1.0 / 2.54
        ws.page_margins.bottom = 1.0 / 2.54

        wb.save(path)
