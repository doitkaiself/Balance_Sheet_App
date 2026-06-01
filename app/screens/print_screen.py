"""印刷プレビュー画面（画面⑤）"""

import tkinter as tk
from tkinter import messagebox, ttk, filedialog
import os
from datetime import date as dt_date
from app.config import (
    FONT_SIZE_LARGE, FONT_SIZE_NORMAL,
    COLOR_BG, COLOR_CANCEL, COLOR_SAVE, TYPE_INCOME, TYPE_EXPENSE,
)
from app import database as db
from app.widgets import RoundedButton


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
                "date": r["date"],
                "summary": summary,
                "income": income,
                "expense": expense,
                "balance": balance,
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
        """PDF を一時ファイルに書き出してシステムの印刷ダイアログを開く"""
        import tempfile
        tmp = tempfile.mktemp(suffix=".pdf")
        try:
            self._write_pdf(tmp)
            os.startfile(tmp, "print")
        except Exception as e:
            messagebox.showerror("エラー", f"印刷に失敗しました。\n\n{e}")

    # ─── PDF 出力 ─────────────────────────────────────────────
    def _export_pdf(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF ファイル", "*.pdf")],
            initialfile=f"会計_{self.year_var.get()}.pdf",
        )
        if not path:
            return
        try:
            self._write_pdf(path)
            messagebox.showinfo("完了", f"PDF を保存しました。\n{path}")
        except Exception as e:
            messagebox.showerror("エラー", f"PDF の保存に失敗しました。\n\n{e}")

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

        year_label = self.year_var.get()
        story = [
            Paragraph(f"{year_label}年度 収支一覧", title_style),
            Spacer(1, 12),
        ]

        header = ["年月日", "摘要", "収入金額", "支払金額", "差引残高"]
        data = [header]
        for row in self._rows:
            data.append([
                row["date"],
                row["summary"],
                f'{row["income"]:,}' if row["income"] else "",
                f'{row["expense"]:,}' if row["expense"] else "",
                f'{row["balance"]:,}',
            ])

        # 列幅（A4幅535pt）
        col_widths_pt = [75, 185, 75, 75, 80]
        table = Table(data, colWidths=col_widths_pt, repeatRows=1)
        table.setStyle(TableStyle([
            ("FONTNAME", (0, 0), (-1, -1), font_name),
            ("FONTSIZE", (0, 0), (-1, -1), 9),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E2E8F0")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
            ("ALIGN", (2, 0), (-1, -1), "RIGHT"),
            ("ALIGN", (0, 0), (1, -1), "LEFT"),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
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
            messagebox.showinfo("完了", f"Excel ファイルを保存しました。\n{path}")
        except Exception as e:
            messagebox.showerror("エラー", f"Excel の保存に失敗しました。\n\n{e}")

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

        year_label = self.year_var.get()
        # タイトル行
        ws.merge_cells("A1:E1")
        title_cell = ws["A1"]
        title_cell.value = f"{year_label}年度 収支一覧"
        title_cell.font = Font(name="游明朝", size=14, bold=True)
        title_cell.alignment = Alignment(horizontal="center", vertical="center")
        ws.row_dimensions[1].height = 28

        # ヘッダー
        headers = ["年月日", "摘要", "収入金額", "支払金額", "差引残高"]
        header_fill = PatternFill(fill_type="solid", fgColor="E2E8F0")
        thin = Side(border_style="thin", color="AAAAAA")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)

        for col_idx, h in enumerate(headers, 1):
            cell = ws.cell(row=2, column=col_idx, value=h)
            cell.font = Font(name="游明朝", size=10, bold=True)
            cell.fill = header_fill
            cell.alignment = Alignment(horizontal="center", vertical="center")
            cell.border = border
        ws.row_dimensions[2].height = 20

        # データ行
        fills = [PatternFill(fill_type="solid", fgColor="FFFFFF"),
                 PatternFill(fill_type="solid", fgColor="F8FAFC")]
        for i, row in enumerate(self._rows):
            r = i + 3
            cells = [
                (row["date"], "left"),
                (row["summary"], "left"),
                (row["income"] if row["income"] else None, "right"),
                (row["expense"] if row["expense"] else None, "right"),
                (row["balance"], "right"),
            ]
            for col_idx, (val, align) in enumerate(cells, 1):
                cell = ws.cell(row=r, column=col_idx, value=val)
                cell.font = Font(name="游明朝", size=10)
                cell.alignment = Alignment(horizontal=align, vertical="center")
                cell.fill = fills[i % 2]
                cell.border = border
                if col_idx >= 3 and val is not None:
                    cell.number_format = "#,##0"
            ws.row_dimensions[r].height = 18

        # 列幅
        col_widths_excel = [12, 30, 13, 13, 14]
        for col_idx, w in enumerate(col_widths_excel, 1):
            ws.column_dimensions[get_column_letter(col_idx)].width = w

        # 余白（cm→inch換算）
        ws.page_margins.left = 0.5 / 2.54
        ws.page_margins.right = 0.5 / 2.54
        ws.page_margins.top = 1.0 / 2.54
        ws.page_margins.bottom = 1.0 / 2.54

        wb.save(path)
