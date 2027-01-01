from unittest.mock import Mock

import pytest

from bench.verify import verify


def test_copy_cleanup_on_runner_error(tmp_path, monkeypatch):
    sandbox = Mock(workdir=tmp_path)
    sandbox.copy_out.side_effect = lambda dest: dest
    monkeypatch.setattr("bench.verify.subprocess.run", Mock(side_effect=OSError))
    with pytest.raises(OSError):
        verify(tmp_path, sandbox)
    assert not sandbox.copy_out.call_args.args[0].exists()
