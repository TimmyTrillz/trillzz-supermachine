"""Materialize the four registered MT5 input combinations."""
import configparser
from pathlib import Path

v2 = Path(__file__).resolve().parent
for name, candidate in (("pullback", 0), ("reversal", 1)):
    for scenario in ("baseline", "stress"):
        config = configparser.ConfigParser(interpolation=None, strict=True)
        config.optionxform = str
        template = "native-filtered.ini" if scenario == "baseline" else "native-stress.ini"
        config.read(v2.parent / template, encoding="utf-8-sig")
        label = f"stellar-v2-{name}-{scenario}"
        config["Tester"].update(Expert="StellarEURUSDResearch.ex5", Report=label)
        config["TesterInputs"].update(Candidate=str(candidate), AuditFile=f"{label}.csv")
        config["Experts"] = {"Enabled": "0"}
        with (v2 / "presets" / f"{name}-{scenario}.ini").open("w", encoding="ascii") as stream:
            config.write(stream, space_around_delimiters=False)
        (v2 / "presets" / f"{name}-{scenario}.set").write_text(
            "\n".join(f"{key}={val}" for key, val in config["TesterInputs"].items()) + "\n", encoding="ascii"
        )
