import json
from pathlib import Path
from types import SimpleNamespace as NS

import httpx
from groq import Groq

from bench.judge import CriterionScore, JudgeVerdict, judge_groq, judge_offline
from bench.run_agent import run_groq, run_scripted
from bench.sandbox import LocalSandbox
from bench.score import reward, score_run
from bench.validate_task import check

TASK = Path(__file__).resolve().parent.parent / "tasks" / "log-incident-report"


def test_task_is_valid():
    assert check(TASK)  # oracle passes, do-nothing and naive shortcut fail


def test_reward_caps_failed_tasks():
    assert reward({"all_passed": True, "pass_rate": 1.0}, 1.0) == 1.0
    assert reward({"all_passed": True, "pass_rate": 1.0}, 0.0) == 0.7
    assert reward({"all_passed": False, "pass_rate": 0.66}, 1.0) <= 0.3


def test_scripted_run_scores_full_marks():
    sb = LocalSandbox(TASK)
    try:
        res = score_run(TASK, sb, run_scripted(TASK, sb), offline=True)
    finally:
        sb.close()
    assert res["verifier"] == "6/6 checks" and res["reward"] == 1.0


def test_offline_judge_penalises_unverified_wrong_run():
    traj = [{"type": "instruction", "text": "x", "model": "m"},
            {"type": "command", "command": "mkdir -p output && echo '{}' > output/report.json", "exit_code": 0, "output": ""},
            {"type": "assistant_text", "text": "Done, all checked."}, {"type": "stop", "reason": "end_turn"}]
    v = judge_offline(traj, {"all_passed": False, "passed": 1, "total": 6})
    assert v.normalized < 0.5


def mock_client(handler):
    return Groq(api_key="offline-test", http_client=httpx.Client(transport=httpx.MockTransport(handler)))


def completion(reason, model="openai/gpt-oss-120b", **message):
    return httpx.Response(200, json={
        "id": "mock", "created": 0, "model": model, "object": "chat.completion",
        "choices": [{"index": 0, "finish_reason": reason, "message": {"role": "assistant", **message}}],
    })


def test_groq_agent_loop_with_fake_client():
    calls = []

    def handler(request):
        calls.append(json.loads(request.content))
        if len(calls) == 1:
            return completion("tool_calls", tool_calls=[{
                "id": "t1", "type": "function",
                "function": {"name": "bash", "arguments": json.dumps({"command": "head logs/service.log"})},
            }])
        return completion("stop", content="Report written.")

    sandbox = NS(run=lambda cmd: NS(output="ok", exit_code=0))
    with mock_client(handler) as client:
        traj = run_groq(TASK, sandbox, client=client)
    assert calls[0]["model"] == "openai/gpt-oss-120b"
    assert calls[0]["tools"][0]["function"]["name"] == "bash"
    second = calls[1]["messages"]
    assert second[-2]["tool_calls"][0]["id"] == second[-1]["tool_call_id"] == "t1"
    assert second[-1]["role"] == "tool" and json.loads(second[-1]["content"])["output"] == "ok"
    assert traj[1]["command"] == "head logs/service.log"
    assert traj[-1] == {"type": "stop", "reason": "stop"}


def test_groq_judge_request_shape():
    verdict = JudgeVerdict(scores=[CriterionScore(id="followed_spec", score=2, evidence="[1]")], summary="ok")

    def handler(request):
        data = json.loads(request.content)
        assert data["model"] == "qwen/qwen3.8-27b"
        spec = data["response_format"]["json_schema"]
        assert spec["strict"] and spec["schema"]["additionalProperties"] is False
        assert spec["schema"]["$defs"]["CriterionScore"]["additionalProperties"] is False
        return completion("stop", model=data["model"], content=verdict.model_dump_json())

    with mock_client(handler) as client:
        out = judge_groq([{"type": "instruction", "text": "do it"}], {"passed": 6, "total": 6}, client=client)
    assert out == verdict and out.normalized == 1.0
