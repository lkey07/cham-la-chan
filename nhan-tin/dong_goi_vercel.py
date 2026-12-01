"""Đóng gói app chat "Chạm" vào deploy-vercel/ để deploy lên Vercel.

Chạy:   python nhan-tin/dong_goi_vercel.py
Rồi:    cd deploy-vercel && npx vercel --prod

Không chép .env, .secret, CSDL SQLite hay dữ liệu đánh giá. Khoá đặt trong Environment Variables của Vercel:
    GEMINI_API_KEY, SECRET_KEY, DATABASE_URL (Neon tự thêm khi nối Storage)
"""
import json
import shutil
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
DICH = GOC / "deploy-vercel"

CHEP = {
    "nhan-tin/app.py": "nhan-tin/app.py",
    "nhan-tin/db.py": "nhan-tin/db.py",
    "nhan-tin/phong_tap.py": "nhan-tin/phong_tap.py",
    "nhan-tin/static": "nhan-tin/static",
    "soi-kich-ban/soi.py": "soi-kich-ban/soi.py",
    "soi-kich-ban/prompt.py": "soi-kich-ban/prompt.py",
    "soi-kich-ban/che_thong_tin.py": "soi-kich-ban/che_thong_tin.py",
    "du-lieu/kich-ban.yaml": "du-lieu/kich-ban.yaml",
}

DIEM_VAO = '''"""Điểm vào cho Vercel: mọi đường dẫn được rewrite về đây, FastAPI tự định tuyến."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "nhan-tin"))
from app import app  # noqa: E402,F401
'''

VERCEL = {
    "regions": ["sin1"],  # Singapore: gần Việt Nam, cùng khu vực với Neon
    "rewrites": [{"source": "/(.*)", "destination": "/api/index"}],
    "functions": {
        "api/index.py": {
            "maxDuration": 60,
            "includeFiles": "{nhan-tin,soi-kich-ban,du-lieu}/**",
        }
    },
}

YEU_CAU = """fastapi>=0.115
google-genai>=1.0
python-dotenv>=1.0
pyyaml>=6
psycopg[binary]>=3.2
"""


def main():
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    if DICH.exists():
        # Giữ lại .vercel/ (liên kết project) giữa các lần đóng gói.
        for p in DICH.iterdir():
            if p.name != ".vercel":
                shutil.rmtree(p) if p.is_dir() else p.unlink()
    DICH.mkdir(exist_ok=True)
    for nguon, dich in CHEP.items():
        s, d = GOC / nguon, DICH / dich
        d.parent.mkdir(parents=True, exist_ok=True)
        if s.is_dir():
            shutil.copytree(s, d)
        else:
            shutil.copy2(s, d)
    # Tự đánh số phiên bản app.js/app.css theo nội dung, để trình duyệt luôn tải bản mới sau mỗi lần deploy.
    import hashlib
    import re
    tinh = DICH / "nhan-tin" / "static"
    ma = hashlib.sha1((tinh / "app.js").read_bytes() + (tinh / "app.css").read_bytes()).hexdigest()[:8]
    trang = tinh / "index.html"
    trang.write_text(re.sub(r"(app\.(?:js|css))\?v=[\w]+", rf"\1?v={ma}", trang.read_text(encoding="utf-8")), encoding="utf-8")
    (DICH / "api").mkdir()
    (DICH / "api" / "index.py").write_text(DIEM_VAO, encoding="utf-8")
    (DICH / "vercel.json").write_text(json.dumps(VERCEL, indent=2), encoding="utf-8")
    (DICH / "requirements.txt").write_text(YEU_CAU, encoding="utf-8")
    (DICH / ".gitignore").write_text(".vercel\n.env*\n", encoding="utf-8")
    (DICH / ".vercelignore").write_text(".vercel\n.env*\n*.db\n.secret\n__pycache__\n", encoding="utf-8")
    so_file = sum(1 for p in DICH.rglob("*") if p.is_file() and ".vercel" not in p.parts)
    bi_mat = [p for p in DICH.rglob("*") if p.name in (".env", ".secret") or p.suffix == ".db"]
    assert not bi_mat, f"Lọt file bí mật: {bi_mat}"
    print(f"Đã đóng gói {so_file} file vào {DICH}")


if __name__ == "__main__":
    main()
