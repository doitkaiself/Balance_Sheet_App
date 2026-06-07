"""会計アプリ エントリーポイント"""

import sys
import ctypes
import tkinter as tk
from app.config import APP_NAME, WINDOW_SIZE, COLOR_BG
from app import database as db
from app.screens.main_screen import MainScreen
from app.screens.entry_screen import EntryScreen
from app.screens.list_screen import ListScreen
from app.screens.print_screen import PrintScreen


def _check_single_instance():
    """
    多重起動を防ぐ。Windows ミューテックスを使い、
    すでに同じアプリが起動中であれば警告してこのプロセスを終了する。
    戻り値のミューテックスハンドルは呼び出し側で保持し続ける（GC 防止）。
    """
    mutex = ctypes.windll.kernel32.CreateMutexW(
        None, False, "Local\\KaiAccountingApp_Mutex_v1"
    )
    if ctypes.windll.kernel32.GetLastError() == 183:
        # 183 = ERROR_ALREADY_EXISTS: すでに同名のミューテックスが存在する
        ctypes.windll.user32.MessageBoxW(
            0,
            "会計アプリはすでに起動しています。\nタスクバーをご確認ください。",
            "多重起動防止",
            0x00000030,  # MB_ICONWARNING
        )
        sys.exit(0)
    return mutex


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry(WINDOW_SIZE)
        self.configure(bg=COLOR_BG)
        self.resizable(True, True)
        self.minsize(800, 600)

        # DB 初期化
        db.init_db()

        # 現在表示中の画面を保持する
        self._current_frame = None

        self.show_main()

    def _switch(self, frame):
        """現在の画面を破棄して新しい画面に切り替える"""
        if self._current_frame is not None:
            self._current_frame.destroy()
        self._current_frame = frame
        frame.pack(fill="both", expand=True)

    # ─── 画面遷移メソッド ────────────────────────────────────
    def show_main(self):
        self._switch(MainScreen(self))

    def show_entry(self, type_):
        """新規入力画面（収入 or 支出）"""
        self._switch(EntryScreen(self, type_))

    def show_entry_edit(self, record_id):
        """既存レコードの編集画面"""
        row = db.get_transaction_by_id(record_id)
        if row is None:
            return
        self._switch(EntryScreen(self, row["type"], edit_id=record_id))

    def show_list(self):
        self._switch(ListScreen(self))

    def show_print(self):
        self._switch(PrintScreen(self))


if __name__ == "__main__":
    _mutex = _check_single_instance()   # ハンドルを保持してGCされないようにする
    app = App()
    app.mainloop()
