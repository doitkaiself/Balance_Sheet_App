"""SQLite データベース操作モジュール"""

import sqlite3
import os
from datetime import datetime

# main.py と同じフォルダに data.db を作成する
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "data.db")


def get_connection():
    """DB 接続を返す"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """テーブルが無ければ作成する（初回起動時）"""
    conn = get_connection()
    try:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id         INTEGER PRIMARY KEY AUTOINCREMENT,
                date       TEXT    NOT NULL,
                type       TEXT    NOT NULL,
                category   TEXT    NOT NULL,
                amount     INTEGER NOT NULL,
                memo       TEXT    DEFAULT '',
                created_at TEXT    NOT NULL,
                updated_at TEXT
            )
        """)
        conn.commit()
    finally:
        conn.close()


def insert_transaction(date, type_, category, amount, memo):
    """取引を1件登録して新規 id を返す"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO transactions (date, type, category, amount, memo, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (date, type_, category, amount, memo, now),
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def update_transaction(id_, date, type_, category, amount, memo):
    """取引を更新する（created_at は変更しない）"""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE transactions SET date=?, type=?, category=?, amount=?, memo=?, updated_at=? "
            "WHERE id=?",
            (date, type_, category, amount, memo, now, id_),
        )
        conn.commit()
    finally:
        conn.close()


def delete_transaction(id_):
    """取引を1件削除する"""
    conn = get_connection()
    try:
        conn.execute("DELETE FROM transactions WHERE id=?", (id_,))
        conn.commit()
    finally:
        conn.close()


def get_last_updated():
    """最終更新日時を文字列で返す（レコードが無ければ None）"""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT MAX(COALESCE(updated_at, created_at)) AS last FROM transactions"
        ).fetchone()
        return row["last"] if row else None
    finally:
        conn.close()


def get_transactions(year=None, month=None, fiscal_year=None):
    """取引一覧を新しい順に返す。fiscal_year（会計年度開始年）または year/month で絞り込み可能"""
    conn = get_connection()
    try:
        sql = "SELECT * FROM transactions WHERE 1=1"
        params = []
        if fiscal_year:
            sql += " AND date >= ? AND date < ?"
            params.append(f"{fiscal_year}-04-01")
            params.append(f"{int(fiscal_year) + 1}-04-01")
        elif year:
            sql += " AND strftime('%Y', date) = ?"
            params.append(str(year))
        if month:
            sql += " AND strftime('%m', date) = ?"
            params.append(f"{int(month):02d}")
        sql += " ORDER BY date DESC, id DESC"
        rows = conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_transaction_by_id(id_):
    """id で1件取得して dict で返す"""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM transactions WHERE id=?", (id_,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def get_available_years():
    """データに含まれる年の一覧を返す"""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT DISTINCT strftime('%Y', date) AS y FROM transactions ORDER BY y DESC"
        ).fetchall()
        return [r["y"] for r in rows]
    finally:
        conn.close()
