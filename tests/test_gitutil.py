import os
import subprocess

from localizer.gitutil import list_source_files, read_blob


def _git(d, *args):
    env = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t",
           "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t"}
    return subprocess.run(["git", "-C", str(d), *args], check=True, capture_output=True,
                          text=True, env=env).stdout.strip()


def test_list_and_read_at_commit(tmp_path):
    _git(tmp_path, "init", "-q")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "pkg" / "a.py").write_text("x = 1\n")
    (tmp_path / "tests" / "test_a.py").write_text("y = 1\n")
    (tmp_path / "README.md").write_text("hi\n")
    _git(tmp_path, "add", ".")
    _git(tmp_path, "commit", "-qm", "c1")
    c1 = _git(tmp_path, "rev-parse", "HEAD")
    (tmp_path / "pkg" / "a.py").write_text("x = 2\n")
    _git(tmp_path, "commit", "-qam", "c2")

    files = list_source_files(tmp_path, c1)
    assert [p for p, _ in files] == ["pkg/a.py"]          # tests and README excluded
    assert read_blob(tmp_path, files[0][1]) == "x = 1\n"   # content as of c1, not HEAD
