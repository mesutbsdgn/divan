#!/usr/bin/env python3
"""
CI & Pytest Log Sanitizer (Token Koruma Aracı)
Gitea Actions, pytest veya test çıktılarındaki gereksiz on binlerce satırı budayarak
yalnızca hata, traceback ve fail bölümlerini (en fazla max_lines kadar) filtreler.

Kullanım:
  cat ci_output.log | python3 sanitize_log.py
  python3 sanitize_log.py --file /opt/projef/logs/ci.log --max-lines 80
"""

import sys
import re
import argparse

def sanitize_logs(input_stream, max_lines=60):
    lines = input_stream.readlines()
    if not lines:
        return "Log boş."

    # Kritik hata işaretçileri
    fail_patterns = [
        r"=+\s*FAILURES\s*=+",
        r"=+\s*ERRORS\s*=+",
        r"Traceback \(most recent call last\):",
        r"AssertionError:",
        r"FAILED\s+[^\s]+",
        r"ERROR\s+[^\s]+",
        r"kasten bozma",
    ]
    regex = re.compile("|".join(fail_patterns), re.IGNORECASE)

    extracted_lines = []
    capture = False
    captured_count = 0

    for idx, line in enumerate(lines):
        if regex.search(line):
            capture = True

        if capture:
            extracted_lines.append(line)
            captured_count += 1
            if captured_count >= max_lines:
                extracted_lines.append(f"\n... [Log kesildi: Maksimum {max_lines} satır hata limiti aşıldı] ...\n")
                break

    # Eğer kritik hata bloğu yakalanamadıysa sadece son 30 satırı ver
    if not extracted_lines:
        extracted_lines = ["... [Açık hata başlığı bulunamadı, son 30 satır listeleniyor] ...\n"]
        extracted_lines.extend(lines[-30:])

    return "".join(extracted_lines)

def main():
    parser = argparse.ArgumentParser(description="CI/Pytest loglarını token dostu hale getirme aracı")
    parser.add_argument("--file", "-f", help="Log dosyasının yolu (varsayılan: stdin)", default=None)
    parser.add_argument("--max-lines", "-m", help="Maksimum satır sayısı", type=int, default=60)
    args = parser.parse_args()

    if args.file:
        with open(args.file, "r", encoding="utf-8", errors="replace") as f:
            print(sanitize_logs(f, max_lines=args.max_lines))
    else:
        print(sanitize_logs(sys.stdin, max_lines=args.max_lines))

if __name__ == "__main__":
    main()
