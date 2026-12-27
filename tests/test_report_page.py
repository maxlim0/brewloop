"""The journal page's script runs in every view and both languages (needs node; skipped without it)."""
import json
import shutil
import subprocess
import unittest
from pathlib import Path

from coffee import journal as J
from coffee.report import build

ROOT = Path(__file__).resolve().parent.parent
STUB = r"""
const fs = require("fs");
const html = fs.readFileSync(0, "utf8");
const js = html.slice(html.indexOf("<script>") + 8, html.indexOf("</script>"));
const out = [];
for (const [lang, hash] of JSON.parse(process.argv[1])) {
  const els = {};
  const el = () => ({ innerHTML: "", clientWidth: 900, style: {}, dataset: {}, querySelectorAll: () => [], replaceChildren() {}, append() {},
                      getBoundingClientRect: () => ({ left: 0, width: 900 }) });
  global.document = { getElementById: id => els[id] || (els[id] = el()), querySelectorAll: () => [], querySelector: () => null, documentElement: {} };
  global.location = { hash, search: "?lang=" + lang, protocol: "file:" };
  global.window = { scrollTo() {} };
  global.localStorage = { getItem: () => null, setItem() {} };
  try { (0, eval)(js); out.push([lang, hash, "ok", (els.main.innerHTML + (els.tiles || {}).innerHTML).length]); }
  catch (e) { out.push([lang, hash, String(e)]); }
}
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "node not installed")
class Page(unittest.TestCase):
    def test_views_render(self):
        recs = J.load(ROOT / "data" / "journal.jsonl")
        page = build(J.state(recs), ROOT, "x")
        views = [[lang, h] for lang in ("ru", "en") for h in ("#now", "#water", "#tools", "#lot/lacava-black-art/espresso", "#lot/brasilia-cerrado/mokka")]
        res = subprocess.run(["node", "-e", STUB, json.dumps(views)], input=page, capture_output=True, text=True, check=True)
        for lang, hash_, status, *size in json.loads(res.stdout):
            self.assertEqual(status, "ok", f"{lang} {hash_}")
            self.assertGreater(size[0], 200, f"{lang} {hash_}")
