from bench.judge import judge_offline


def test_failed_report_read():
    for code, expected in [(1, 0), (0, 2)]:
        step = {"type": "command", "command": "cat output/report.json", "exit_code": code}
        verdict = judge_offline([step], {"all_passed": False})
        scores = {s.id: s.score for s in verdict.scores}
        assert scores["verified_output"] == expected
