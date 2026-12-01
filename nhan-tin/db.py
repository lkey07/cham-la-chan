"""Lớp cơ sở dữ liệu tối giản: SQLite khi chạy trên máy, Postgres khi có DATABASE_URL (Vercel + Neon).

Mọi câu SQL viết với dấu "?"; khi chạy Postgres tự đổi sang "%s".
"""
import os
import sqlite3
import threading
from contextlib import contextmanager
from pathlib import Path

URL = os.getenv("DATABASE_URL") or os.getenv("POSTGRES_URL") or ""
LA_PG = URL.startswith(("postgres://", "postgresql://"))
FILE_SQLITE = Path(os.getenv("SQLITE_PATH", Path(__file__).resolve().parent / "du-lieu-chat.db"))

_BANG = """
CREATE TABLE IF NOT EXISTS nguoi_dung (
    id {PK},
    so_dien_thoai TEXT NOT NULL UNIQUE,
    ten_hien_thi TEXT NOT NULL,
    mat_khau TEXT NOT NULL,
    dong_y_luc BIGINT,
    la_chan_bat INTEGER NOT NULL DEFAULT 0,
    tao_luc BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS hoi_thoai (
    id {PK},
    cap TEXT NOT NULL UNIQUE,
    tao_luc BIGINT NOT NULL
);
CREATE TABLE IF NOT EXISTS thanh_vien (
    hoi_thoai_id BIGINT NOT NULL,
    nguoi_dung_id BIGINT NOT NULL,
    da_doc_den BIGINT NOT NULL DEFAULT 0,
    la_chan INTEGER NOT NULL DEFAULT 1,
    bo_qua TEXT,
    PRIMARY KEY (hoi_thoai_id, nguoi_dung_id)
);
CREATE TABLE IF NOT EXISTS tin_nhan (
    id {PK},
    hoi_thoai_id BIGINT NOT NULL,
    nguoi_gui_id BIGINT NOT NULL,
    noi_dung TEXT NOT NULL,
    tao_luc BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS tin_nhan_ht ON tin_nhan (hoi_thoai_id, id);
CREATE TABLE IF NOT EXISTS phan_tich (
    id {PK},
    hoi_thoai_id BIGINT NOT NULL,
    nguoi_dung_id BIGINT NOT NULL,
    den_tin_id BIGINT NOT NULL,
    muc_do TEXT NOT NULL,
    buoc INTEGER NOT NULL,
    ket_qua TEXT NOT NULL,
    phan_hoi TEXT,
    tao_luc BIGINT NOT NULL
);
CREATE INDEX IF NOT EXISTS phan_tich_ht ON phan_tich (hoi_thoai_id, nguoi_dung_id, id);
CREATE TABLE IF NOT EXISTS vong_tron (
    id {PK},
    nguoi_dung_id BIGINT NOT NULL,
    thu_tu INTEGER NOT NULL,
    ten_goi TEXT NOT NULL,
    so_dien_thoai TEXT NOT NULL,
    kenh TEXT NOT NULL,
    xung_ho TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ket_ban (
    tu_id BIGINT NOT NULL,
    den_id BIGINT NOT NULL,
    trang_thai TEXT NOT NULL,
    tao_luc BIGINT NOT NULL,
    PRIMARY KEY (tu_id, den_id)
);
CREATE TABLE IF NOT EXISTS chan (
    nguoi_chan BIGINT NOT NULL,
    bi_chan BIGINT NOT NULL,
    bao_cao INTEGER NOT NULL DEFAULT 0,
    tao_luc BIGINT NOT NULL,
    PRIMARY KEY (nguoi_chan, bi_chan)
);
CREATE TABLE IF NOT EXISTS phong_tap (
    hoi_thoai_id BIGINT PRIMARY KEY,
    kich_ban TEXT NOT NULL,
    bot_id BIGINT NOT NULL,
    luot INTEGER NOT NULL DEFAULT 0,
    nghi INTEGER NOT NULL DEFAULT 0,
    hang_doi TEXT NOT NULL DEFAULT '[]',
    gui_luc BIGINT NOT NULL DEFAULT 0,
    ket TEXT
)
"""

# Cột thêm sau khi CSDL thật đã có dữ liệu: tự thêm nếu thiếu (không cần chạy migration tay).
_COT_THEM = [
    ("nguoi_dung", "loai", "TEXT NOT NULL DEFAULT 'nguoi'"),   # nguoi | khach | bot
    ("thanh_vien", "ghim_luc", "BIGINT"),
    ("thanh_vien", "tat_bao", "INTEGER NOT NULL DEFAULT 0"),
    ("thanh_vien", "xoa_den", "BIGINT NOT NULL DEFAULT 0"),
    ("phong_tap", "cho_ai", "BIGINT NOT NULL DEFAULT 0"),     # lúc người dùng nhắn, đang chờ bot (AI) trả lời
    ("phong_tap", "dang_soan", "BIGINT NOT NULL DEFAULT 0"),  # lúc AI bắt đầu soạn (để hiện "đang soạn tin")
]

_khoi_tao = False
_khoa = threading.Lock()


def _ket_noi():
    if not LA_PG and os.getenv("VERCEL"):
        raise RuntimeError("Thiếu DATABASE_URL: Vercel không có ổ đĩa lâu dài, cần nối một Postgres (Neon).")
    if LA_PG:
        import psycopg
        from psycopg.rows import dict_row

        # prepare_threshold=None: Neon dùng pooler (PgBouncer) nên không dùng prepared statement phía server.
        return psycopg.connect(URL, row_factory=dict_row, autocommit=False, connect_timeout=10, prepare_threshold=None)
    c = sqlite3.connect(FILE_SQLITE, timeout=15, check_same_thread=False)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    return c


class _Phien:
    def __init__(self, conn):
        self.conn = conn

    def _sql(self, sql: str) -> str:
        return sql.replace("?", "%s") if LA_PG else sql

    def mot(self, sql: str, *tham_so) -> dict | None:
        cur = self.conn.execute(self._sql(sql), tham_so)
        r = cur.fetchone()
        return dict(r) if r is not None else None

    def nhieu(self, sql: str, *tham_so) -> list[dict]:
        cur = self.conn.execute(self._sql(sql), tham_so)
        return [dict(r) for r in cur.fetchall()]

    def chay(self, sql: str, *tham_so) -> int:
        """Chạy câu lệnh, trả số dòng bị ảnh hưởng."""
        return self.conn.execute(self._sql(sql), tham_so).rowcount


def _tao_bang(conn):
    pk = "BIGSERIAL PRIMARY KEY" if LA_PG else "INTEGER PRIMARY KEY AUTOINCREMENT"
    for cau in _BANG.replace("{PK}", pk).split(";"):
        if cau.strip():
            conn.execute(cau)
    for bang, cot, kieu in _COT_THEM:
        if LA_PG:
            conn.execute(f"ALTER TABLE {bang} ADD COLUMN IF NOT EXISTS {cot} {kieu}")
        elif not any(r[1] == cot for r in conn.execute(f"PRAGMA table_info({bang})").fetchall()):
            conn.execute(f"ALTER TABLE {bang} ADD COLUMN {cot} {kieu}")
    conn.commit()


@contextmanager
def phien():
    """Mỗi request một kết nối (hợp với serverless). Tự commit nếu không lỗi."""
    global _khoi_tao
    conn = _ket_noi()
    try:
        if not _khoi_tao:
            with _khoa:
                if not _khoi_tao:
                    _tao_bang(conn)
                    _khoi_tao = True
        yield _Phien(conn)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
