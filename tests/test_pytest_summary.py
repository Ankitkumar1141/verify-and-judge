from types import SimpleNamespace

from bench.verify import verify


def test_captured_output_does_not_change_counts(monkeypatch, tmp_path):
    result = SimpleNamespace(
        stdout="Captured stdout\n99 passed\n1 failed, 2 passed, 1 error in 0.10s\n",
        stderr="", returncode=1,
    )
    monkeypatch.setattr("bench.verify.subprocess.run", lambda *a, **kw: result)
    score = verify(tmp_path, SimpleNamespace(workdir=tmp_path))
    assert score["total"] == 4
    assert score["pass_rate"] == 0.5
    assert "99 passed" in score["log"]
