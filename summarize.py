"""reports/ altındaki SkillSpector JSON raporlarını tek tabloda özetler (reports/SUMMARY.md).

Statik tarayıcılar gürültülüdür; bu yüzden bulgular ikiye ayrılır:
  - "içerik" bulguları: prompt injection, sızdırma, tehlikeli kod, tedarik zinciri vb.
  - "kapsam" bulguları (analysis-evasion): yalnız "dosya tam taranamadı" uyarısıdır, kötü niyet göstermez.
"""
import json
import sys
from collections import Counter
from pathlib import Path

COVERAGE_CATEGORIES = {"analysis-evasion"}
ORDER = {"CRITICAL": 4, "HIGH": 3, "MEDIUM": 2, "LOW": 1, "INFO": 0}


def load(path: Path):
    try:
        return json.loads(path.read_text())
    except (OSError, json.JSONDecodeError):
        return None


def main(directory: str) -> int:
    rows = []
    for path in sorted(Path(directory).glob("*.json")):
        if path.name in {"selftest.json"}:
            continue
        report = load(path)
        if not report or "issues" not in report:
            continue
        issues = report["issues"]
        content = [i for i in issues if i.get("category") not in COVERAGE_CATEGORIES]
        high = [i for i in content if str(i.get("severity", "")).upper() in {"HIGH", "CRITICAL"}]
        risk = report.get("risk_assessment") or {}
        rows.append({
            "name": report.get("skill", {}).get("name", path.stem),
            "source": report.get("skill", {}).get("source", ""),
            "score": risk.get("score", 0),
            "severity": risk.get("severity", "?"),
            "recommendation": risk.get("recommendation", "?"),
            "content": len(content),
            "high": len(high),
            "coverage": len(issues) - len(content),
            "categories": Counter(i.get("category") for i in content),
            "report": path.name,
        })
    rows.sort(key=lambda r: (-r["high"], -r["score"], r["name"]))

    lines = ["# Skill-Koru tarama özeti", "", f"Taranan skill: {len(rows)}", "",
             "| Skill | Skor | Öneri | İçerik bulgusu | Yüksek+ | Kapsam uyarısı | Başlıca kategoriler |",
             "|---|---:|---|---:|---:|---:|---|"]
    for r in rows:
        cats = ", ".join(f"{c} ×{n}" for c, n in r["categories"].most_common(3)) or "—"
        lines.append(f"| {r['name']} | {r['score']} | {r['recommendation']} | {r['content']} | {r['high']} | {r['coverage']} | {cats} |")
    clean = sum(1 for r in rows if r["content"] == 0)
    flagged = sum(1 for r in rows if r["high"] > 0)
    lines += ["", f"İçerik bulgusu olmayan: {clean} · Yüksek/kritik içerik bulgusu olan: {flagged}", ""]
    Path(directory, "SUMMARY.md").write_text("\n".join(lines))
    print("\n".join(lines[:60]))
    print(f"\n(Tam özet: {directory}/SUMMARY.md)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "reports"))
