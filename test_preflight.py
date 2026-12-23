import contextlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

from preflight import audit, github_name, main


class Rules(unittest.TestCase):
    def scan(self, text):
        files = ["README.md", "docs/FAQ.md", "images/a b.png"]
        return list(audit(text, files, "README.md", "alice/demo"))

    def test_clone(self):
        issue, = self.scan("~~~sh\n$ git clone https://github.com/alice/old.git\n~~~")
        self.assertEqual((issue.rule, issue.line), ("clone", 2))

    def test_ssh(self):
        self.assertEqual(github_name("git@github.com:alice/demo.git"), "alice/demo")
        self.assertFalse(self.scan("    git clone git@github.com:Alice/Demo.git"))

    def test_clone_options(self):
        for flags in ("--depth 1", "--depth=1 --single-branch", "-b main",
                      "--filter=blob:none --recurse-submodules", "--"):
            with self.subTest(flags=flags):
                command = f'    git clone {flags} "https://github.com/alice/old.git" local'
                self.assertEqual(self.scan(command)[0].rule, "clone")
                self.assertFalse(self.scan(command.replace("old", "demo")))

    def test_unknown_option_or_incomplete_input(self):
        for arguments in ("--unknown https://github.com/alice/old", "--depth", "'unclosed"):
            self.assertFalse(self.scan("    git clone " + arguments))

    def test_clone_does_not_read_destination_as_source(self):
        self.assertFalse(self.scan("    git clone ./vendor https://github.com/alice/old"))

    def test_example(self):
        self.assertEqual(self.scan("    git clone <repo-url>")[0].rule, "placeholder")

    def test_case_sensitive(self):
        self.assertEqual(self.scan("[faq](docs/faq.md)")[0].rule, "case")

    def test_image_directory_and_fragment(self):
        self.assertFalse(self.scan("![i](images/a%20b.png) [docs](docs/) [q](docs/FAQ.md#q)"))

    def test_reference(self):
        self.assertEqual(self.scan("[setup][s]\n\n[s]: setup.md")[0].rule, "missing")

    def test_ignore_code_and_web(self):
        self.assertFalse(self.scan("`[fake](gone)` [user](https://example.org) [here](#h)"))

    def test_nested(self):
        self.assertFalse(list(audit("[x](../a)", ["a"], "docs/start.md", None)))

    def test_table(self):
        self.assertEqual(self.scan("| link |\n| --- |\n| [x](gone) |")[0].rule, "missing")

    def test_script(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)

            def git(*args):
                subprocess.run(["git", "-C", tmp, *args], check=True, capture_output=True)

            git("init", "-q")
            (path / "README.md").write_text("[x](untracked.md)")
            (path / "untracked.md").touch()
            git("add", "README.md")
            git("-c", "user.name=Test", "-c", "user.email=test@example.org",
                "-c", "commit.gpgsign=false", "commit", "-m", "fixture")
            (path / "README.md").write_text("edited")
            with contextlib.redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main([tmp, "--json"]), 1)
                self.assertEqual(json.loads(output.getvalue())["findings"][0]["rule"], "missing")
            git("add", "untracked.md")
            git("-c", "user.name=Test", "-c", "user.email=test@example.org",
                "-c", "commit.gpgsign=false", "commit", "-m", "track file")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main([tmp, "--repo", "alice/demo"]), 0)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(main([tmp, "--readme", "missing"]), 2)


if __name__ == "__main__":
    unittest.main()
