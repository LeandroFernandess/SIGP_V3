"""scripts/check_svg_only.py (RNF13, CA-RNF.7)."""

import contextlib
import io
import tempfile
from pathlib import Path

from django.test import SimpleTestCase

from scripts.check_svg_only import find_violations, main


class CheckSvgOnlyTests(SimpleTestCase):
    def setUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def write(self, name: str, content: str = "") -> None:
        target = self.root / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def test_clean_tree_has_no_violations(self) -> None:
        self.write("icons/logo.svg", '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1 1"/>')
        self.write("app/App.tsx", 'import { Check } from "lucide-react";\n')
        self.assertEqual(find_violations(self.root), [])

    def test_raster_images_are_reported(self) -> None:
        for name in ("a.png", "b.JPG", "c.jpeg", "d.gif", "e.webp"):
            self.write(f"img/{name}")
        self.assertEqual(len(find_violations(self.root)), 5)

    def test_icon_font_imports_are_reported(self) -> None:
        self.write("main.tsx", 'import "@fortawesome/fontawesome-free/css/all.css";\n')
        self.write("styles.css", '@import "bootstrap-icons/font/bootstrap-icons.css";\n')
        self.write("fonts/icons.woff2")
        self.assertEqual(len(find_violations(self.root)), 3)

    def test_names_that_merely_contain_a_package_name_are_accepted(self) -> None:
        # "sectionIcons" contém "ionicons".
        self.write("a.ts", 'import { SECTION_ICONS } from "../app/sectionIcons";\n')
        self.assertEqual(find_violations(self.root), [])

    def test_google_fonts_icon_families_are_reported(self) -> None:
        self.write(
            "icons.css",
            '@import url("https://fonts.googleapis.com/icon?family=Material+Icons");\n',
        )
        self.write(
            "symbols.css",
            '@import url("https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined");\n',
        )
        self.write(
            "text.css",
            '@import url("https://fonts.googleapis.com/css2?family=Inter");\n',
        )
        self.assertEqual(len(find_violations(self.root)), 2)

    def test_prefixed_and_scoped_icon_font_packages_are_still_reported(self) -> None:
        self.write("a.ts", 'import "vue-material-icons/styles.css";\n')
        self.write("b.ts", 'import "ionicons/dist/css/ionicons.min.css";\n')
        self.write("c.css", '@import "~font-awesome/css/font-awesome.css";\n')
        self.write("d.css", 'a { src: url("../vendor/remixicon.woff"); }\n')
        self.assertEqual(len(find_violations(self.root)), 4)

    def test_svg_without_view_box_is_reported(self) -> None:
        self.write("icons/x.svg", '<svg width="1" height="1"/>')
        self.assertEqual(len(find_violations(self.root)), 1)


class CheckSvgOnlyCliTests(SimpleTestCase):
    def run_main(self, *argv: str) -> tuple[int, str]:
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            code = main(list(argv))
        return code, output.getvalue()

    def test_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            self.assertEqual(self.run_main(directory)[0], 0)
            (Path(directory) / "foto.png").write_bytes(b"x")
            code, output = self.run_main(directory)
        self.assertEqual(code, 1)
        self.assertIn("foto.png", output)
        self.assertEqual(self.run_main("/caminho/que/nao/existe")[0], 2)
