"""Gom đúng các file cần để đưa web lên Hugging Face Spaces vào thư mục deploy-hf/.

    python web/dong_goi.py

Không bao giờ chép file .env (key nằm trong phần Secrets của Space).
"""
import shutil
from pathlib import Path

GOC = Path(__file__).resolve().parent.parent
RA = GOC / "deploy-hf"

README = """---
title: Soi kịch bản
emoji: 🔎
colorFrom: pink
colorTo: red
sdk: docker
app_port: 7860
pinned: false
---

Soi kịch bản: dán đoạn chat đáng ngờ, AI cho biết đây là kịch bản lừa đảo nào, đang ở bước nào và kẻ lừa sẽ làm gì tiếp.
"""

DOCKERFILE = """FROM python:3.12-slim
RUN useradd -m -u 1000 user
USER user
ENV PATH="/home/user/.local/bin:$PATH" PYTHONUNBUFFERED=1
WORKDIR /home/user/app
COPY --chown=user web/requirements.txt .
RUN pip install --no-cache-dir --user -r requirements.txt
COPY --chown=user . .
CMD ["uvicorn", "web.app:app", "--host", "0.0.0.0", "--port", "7860", "--proxy-headers", "--forwarded-allow-ips", "*"]
"""

FILES = [
    "du-lieu/kich-ban.yaml",
    "soi-kich-ban/prompt.py",
    "soi-kich-ban/soi.py",
    "soi-kich-ban/che_thong_tin.py",
    "soi-kich-ban/doc_anh.py",
    "web/app.py",
    "web/index.html",
    "web/vi-du-anh.jpg",
    "web/requirements.txt",
]

if RA.exists():
    shutil.rmtree(RA)
for f in FILES:
    dich = RA / f
    dich.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(GOC / f, dich)
(RA / "README.md").write_text(README, encoding="utf-8")
(RA / "Dockerfile").write_text(DOCKERFILE, encoding="utf-8")
assert not list(RA.rglob(".env")), "Không được có file .env trong gói deploy"
print(f"Đã gom {len(FILES) + 2} file vào {RA}")
for p in sorted(RA.rglob("*")):
    if p.is_file():
        print("  ", p.relative_to(RA))
