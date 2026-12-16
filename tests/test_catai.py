import resource
import subprocess
import tempfile
import unittest
from pathlib import Path

CATAI = Path(__file__).resolve().parents[1] / "HOME/.local/bin/catai"


def limit_output():
    # Bound disk usage if catai starts copying its own output again.
    resource.setrlimit(resource.RLIMIT_FSIZE, (1 << 20, 1 << 20))


class CataiTest(unittest.TestCase):
    def test_repeated_exclusions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name in (
                "src/main.ts", "src/lib/main.test.ts", "src/lib/legacy/old.ts",
                "src/lib/build/output.ts", "src/.env", "other/main.ts",
            ):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("code")
            result = subprocess.check_output(
                [CATAI, "-x", "legacy/", "src", "--exclude=*.test.ts", "-x", "./lib/build"],
                cwd=root,
            )
            self.assertEqual(result, b'<file path="src/main.ts">\ncode\n</file>\n\n')

    def test_path_glob_with_dirty_filter(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            subprocess.run(["git", "init", "-q"], cwd=root, check=True)
            for name in ("src/sub/test.py", "other/src/test.py", "ignored.py"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("code")
            (root / ".git/info/exclude").write_text("ignored.py\n")
            result = subprocess.check_output(
                [CATAI, "-d", "-x", "src/**/test.py"], cwd=root,
            )
            self.assertEqual(result, b'<file path="other/src/test.py">\ncode\n</file>\n\n')

    def test_skips_redirected_output_and_hard_links(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data = b"x" * 150_000  # Flush stdout before reaching the output file.
            (root / "a.txt").write_bytes(data)
            (root / "z.txt").write_bytes(b"last\n")
            output = root / "out.txt"
            with output.open("wb") as out:
                (root / "alias.txt").hardlink_to(output)
                subprocess.run(
                    [CATAI], cwd=root, stdout=out, preexec_fn=limit_output,
                    check=True, timeout=5,
                )
            self.assertEqual(
                output.read_bytes(),
                b'<file path="a.txt">\n' + data + b'\n</file>\n\n'
                b'<file path="z.txt">\nlast\n</file>\n\n',
            )
