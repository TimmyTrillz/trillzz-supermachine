"""Build outputs/backtest_lab/backtest_lab.html from the template + result JSONs (demo always; honest section if present)."""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAB = os.path.join(ROOT, "outputs", "backtest_lab")


def main():
    yt = json.load(open(os.path.join(ROOT, "outputs", "demo_overfit", "overfit_demo.json"), encoding="utf-8"))
    yt = {k: v for k, v in yt.items() if k not in ("is_gross_all", "top20")}
    data = {"youtube": yt}
    hp = os.path.join(ROOT, "outputs", "multi_trend", "lab_section.json")
    extra = ""
    if os.path.isfile(hp):
        data["honest"] = json.load(open(hp, encoding="utf-8"))
        extra = open(os.path.join(LAB, "honest_section.js"), encoding="utf-8").read()
    fp = os.path.join(ROOT, "outputs", "multi_trend", "fn25_lab_section.json")
    if os.path.isfile(fp):
        data["final"] = json.load(open(fp, encoding="utf-8"))
        extra += "\n" + open(os.path.join(LAB, "final_section.js"), encoding="utf-8").read()
    mp = os.path.join(ROOT, "outputs", "multi_trend", "mt3_lab_section.json")
    if os.path.isfile(mp):
        data["mt3"] = json.load(open(mp, encoding="utf-8"))
    lp = os.path.join(ROOT, "outputs", "m30_long", "lab_section.json")
    if os.path.isfile(lp):
        data["m30long"] = json.load(open(lp, encoding="utf-8"))
        extra += "\n" + open(os.path.join(LAB, "m30long_section.js"), encoding="utf-8").read()
    xp = os.path.join(ROOT, "outputs", "fx_factory", "lab_section.json")
    if os.path.isfile(xp):
        data["factory"] = json.load(open(xp, encoding="utf-8"))
        extra += "\n" + open(os.path.join(LAB, "factory_section.js"), encoding="utf-8").read()
    op = os.path.join(ROOT, "outputs", "m22_oil_cad", "lab_section.json")
    if os.path.isfile(op):
        data["m22"] = json.load(open(op, encoding="utf-8"))
        extra += "\n" + open(os.path.join(LAB, "m22_section.js"), encoding="utf-8").read()
    gp = os.path.join(ROOT, "outputs", "m66_gold_breakout", "lab_section.json")
    if os.path.isfile(gp):
        data["m66"] = json.load(open(gp, encoding="utf-8"))
        extra += chr(10) + open(os.path.join(LAB, "m66_section.js"), encoding="utf-8").read()
    fp2 = os.path.join(ROOT, "outputs", "m63_gold_fix", "lab_section.json")
    if os.path.isfile(fp2):
        data["m63r"] = json.load(open(fp2, encoding="utf-8"))
        extra += chr(10) + open(os.path.join(LAB, "m63r_section.js"), encoding="utf-8").read()
    html = open(os.path.join(LAB, "template.html"), encoding="utf-8").read()
    html = html.replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    if extra:
        html = html.replace("window.renderHonest = window.renderHonest || function () {};", extra)
    out = os.path.join(LAB, "backtest_lab.html")
    open(out, "w", encoding="utf-8").write(html)
    print(out, os.path.getsize(out))


if __name__ == "__main__":
    main()
