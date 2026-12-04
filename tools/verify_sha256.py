#!/usr/bin/env python3
"""تحقق سريع من سلامة حزمة التعريب قبل النشر أو بعد التحميل.

الاستخدام:
    python tools/verify_sha256.py "H:/Programs/Milki Delivery"
    python tools/verify_sha256.py "H:/Programs/Milki Delivery" --zip MilkiDelivery_Arabic_v1.0.zip

يقرأ SHA256SUMS.txt (كل سطر: <hash>  <اسم الملف>) ويتأكد أن كل ملف موجود
وبصمته مطابقة. مع --zip يطبع بصمة الأرشيف وحجمه لمقارنتهما بصفحة الإصدار.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

CHUNK = 1024 * 1024


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(CHUNK), b""):
            digest.update(block)
    return digest.hexdigest()


def stage(message: str) -> None:
    print(f"\n| {message}:\n")


def fail(message: str) -> None:
    print(f"   FAIL {message}")


def main() -> int:
    parser = argparse.ArgumentParser(description="التحقق من بصمات حزمة التعريب")
    parser.add_argument("folder", help="مجلد الحزمة الذي يحتوي SHA256SUMS.txt")
    parser.add_argument("--zip", dest="zip_name", help="اسم ملف ZIP داخل المجلد لطبع بصمته")
    args = parser.parse_args()

    folder = Path(args.folder)
    if not folder.is_dir():
        print(f"! المجلد غير موجود: {folder}")
        return 2

    sums = folder / "SHA256SUMS.txt"
    if not sums.is_file():
        print(f"! لا يوجد {sums}")
        return 2

    ok = bad = missing = 0
    stage("بصمات SHA256SUMS.txt")
    for raw in sums.read_text(encoding="utf-8-sig").splitlines():
        line = raw.strip()
        if not line:
            continue
        parts = line.split(None, 1)
        if len(parts) != 2:
            fail(f"سطر غير مفهوم: {line}")
            bad += 1
            continue
        expected, name = parts[0].lower(), parts[1].strip().lstrip("*")
        target = (folder / name).resolve()
        if not target.is_file():
            fail(f"مفقود: {name}")
            missing += 1
            continue
        actual = sha256_file(target)
        if actual == expected:
            print(f"   ok   {name}")
            ok += 1
        else:
            fail(f"{name}\n        متوقع {expected}\n        فعلي  {actual}")
            bad += 1

    if args.zip_name:
        archive = folder / args.zip_name
        stage("الأرشيف")
        if not archive.is_file():
            fail(f"مفقود: {args.zip_name}")
            missing += 1
        else:
            print(f"   الملف : {archive.name}")
            print(f"   الحجم : {archive.stat().st_size:,} بايت")
            print(f"   SHA256: {sha256_file(archive)}")

    print(f"\nالنتيجة: {ok} مطابق · {bad} مخالف · {missing} مفقود")
    return 0 if bad == 0 and missing == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
