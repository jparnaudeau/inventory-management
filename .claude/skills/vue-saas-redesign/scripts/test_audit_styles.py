# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Jerome PARNAUDEAU
"""Tests for audit_styles.py (run: python3 -m pytest scripts/ or python3 scripts/test_audit_styles.py)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import audit_styles  # noqa: E402


def write(root: Path, relative: str, content: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


class AuditStylesTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def test_reports_hex_and_rgb_in_vue_style_block_with_line_numbers(self):
        write(self.root, "App.vue", (
            "<template>\n"
            "  <div style=\"color: #fff\"></div>\n"
            "</template>\n"
            "<style scoped>\n"
            ".a { color: #0f172a; }\n"
            ".b { background: rgba(0, 0, 0, 0.1); }\n"
            "</style>\n"
        ))
        report = audit_styles.audit(self.root)
        self.assertEqual(report["App.vue"], [
            {"line": 5, "value": "#0f172a"},
            {"line": 6, "value": "rgba(0, 0, 0, 0.1)"},
        ])

    def test_ignores_template_and_script_colors(self):
        write(self.root, "Chart.vue", (
            "<template><svg fill=\"#123456\"></svg></template>\n"
            "<script>const c = '#abcdef'</script>\n"
            "<style>.x { color: var(--color-text); }</style>\n"
        ))
        self.assertEqual(audit_styles.audit(self.root), {})

    def test_ignores_comments_and_keeps_line_numbers(self):
        write(self.root, "site.css", "/* old: #ffffff\n   still old */\n.a { color: #111; }\n")
        self.assertEqual(audit_styles.audit(self.root)["site.css"], [{"line": 3, "value": "#111"}])

    def test_skips_tokens_file_and_vendor_dirs(self):
        write(self.root, "styles/tokens.css", ":root { --color-text: #15202e; }\n")
        write(self.root, "node_modules/lib/x.css", ".a { color: #000; }\n")
        write(self.root, ".cache/y.css", ".a { color: #000; }\n")
        self.assertEqual(audit_styles.audit(self.root), {})

    def test_does_not_match_ids_that_look_like_hex(self):
        write(self.root, "a.css", "#header { color: var(--color-text); }\n#add { margin: 0; }\n")
        # "#add" is a valid 3-digit hex pattern: selectors are a known limit,
        # reported so a person decides; plain words longer than 8 chars are not.
        write(self.root, "b.css", "#navigation { margin: 0; }\n")
        report = audit_styles.audit(self.root)
        self.assertNotIn("b.css", report)

    def test_reports_named_colors_but_not_property_or_class_names(self):
        write(self.root, "a.css", (
            ".red { white-space: nowrap; }\n"
            ".a { color: white; border: 1px solid black; }\n"
            ".b { --gray-ish: var(--color-border); }\n"
        ))
        values = [item["value"] for item in audit_styles.audit(self.root)["a.css"]]
        self.assertEqual(values, ["white", "black"])

    def test_main_exit_codes(self):
        self.assertEqual(audit_styles.main([str(self.root)]), 0)
        write(self.root, "a.css", ".a { color: hsl(0, 0%, 0%); }\n")
        self.assertEqual(audit_styles.main([str(self.root)]), 1)
        self.assertEqual(audit_styles.main([str(self.root / "missing")]), 2)


if __name__ == "__main__":
    unittest.main()
