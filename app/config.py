# アプリ全体の設定定数

APP_NAME = "会計アプリ"
WINDOW_SIZE = "900x700"

# フォントサイズ（高齢者向けに大きめ）
FONT_SIZE_NORMAL = 16
FONT_SIZE_LARGE = 20
FONT_SIZE_TITLE = 26

# ボタンサイズ
BTN_WIDTH = 18
BTN_HEIGHT = 2

# 配色
COLOR_BG = "#FFFFFF"          # 背景：白
COLOR_INCOME = "#2563EB"      # 収入ボタン：青
COLOR_EXPENSE = "#DC2626"     # 支出ボタン：赤
COLOR_LIST = "#16A34A"        # 一覧ボタン：緑
COLOR_CANCEL = "#6B7280"      # キャンセル：グレー
COLOR_SAVE = "#2563EB"        # 保存ボタン：青
COLOR_HEADER = "#F3F4F6"      # テーブルヘッダー背景
COLOR_ERROR = "#DC2626"       # エラー文字：赤

# 収入・支出共通カテゴリ
CATEGORIES = [
    "交付金",
    "振興費",
    "会議費",
    "雑収入",
    "指導派遣費",
    "通信事務費",
    "繰越金",
    "次年度へ繰越",
    "その他",
]

# DB の種別値
TYPE_INCOME = "収入金額"
TYPE_EXPENSE = "支払金額"
