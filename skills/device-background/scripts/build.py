"""Build portable offline HTML with current validated seed data."""
import json, pathlib
from registry import validate
root=pathlib.Path(__file__).resolve().parents[1]
data=json.loads((root/"assets/data.json").read_text())
validate(data)
template=(root/"assets/configurator.template.html").read_text()
payload=json.dumps(data,ensure_ascii=False,separators=(",",":")).replace("<","\\u003c")
assert template.count("/*__DATA__*/") == 1
(root/"assets/configurator.html").write_text(template.replace("/*__DATA__*/",payload))
