from pathlib import Path
t = Path("template.html").read_text(encoding="utf-8")
d = Path("data.json").read_text(encoding="utf-8").replace("<", "\\u003c")
t = t.replace("/*__TERM__*/", Path("term.js").read_text(encoding="utf-8"))
assert t.count("__DATA__") == 1
Path("sos-station-orbitale.html").write_text(t.replace("__DATA__", d), encoding="utf-8")
print(len(t.replace("__DATA__", d)) // 1024, "Ko")
