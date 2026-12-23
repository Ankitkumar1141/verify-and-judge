# Verify and Judge

Evaluate a command-line AI agent on two questions. Did it produce the right answer? How did it get there?

The included task asks the agent to turn a synthetic service log into `output/report.json`. Some informational messages contain the word `ERROR`. Counting every match gives the wrong result. The agent must check the log level, report four incident statistics, and leave the log unchanged.

## Quick start

Run the setup for your platform from the project root. The Python dependencies are Groq, Pydantic, PyYAML, and pytest.

**Linux** — use Python 3.12 or 3.13, Bash, `awk`, `grep`, and standard Unix utilities.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

**Windows** requires Python and Git for Windows with `git` on PATH. Run these commands in Git Bash. The local runner uses Git Bash and maps `python3` to your active Python interpreter.

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
```

### Try it offline

```bash
python -m bench.validate_task tasks/log-incident-report
python -m bench.run_agent tasks/log-incident-report --scripted
python -m pytest -q
```

Validation checks that the reference solution passes and that both an empty run and a naive text search fail. The scripted demo runs fixed commands in a temporary directory and uses a rule-based judge. It needs no API key or Docker.

### Run a live agent

Start Docker and set `GROQ_API_KEY` in the host shell. The SDK reads the environment variable. The project does not load `.env` automatically.

```bash
read -rsp "Groq API key: " GROQ_API_KEY
export GROQ_API_KEY
python -m bench.run_agent tasks/log-incident-report --docker
```

| Role | Groq model | Responsibility |
| --- | --- | --- |
| Agent | [GPT-OSS 120B](https://console.groq.com/docs/model/openai/gpt-oss-120b) | Calls the Bash tool to inspect the log and write the report |
| Judge | [Qwen 3.8 27B](https://console.groq.com/docs/model/qwen/qwen3.8-27b) | Scores the recorded steps against the rubric and cites evidence |

Use `--docker` for live runs. Without it, model-generated commands run directly on your machine. Docker disables networking inside the task container. The host still sends task instructions, command output, and evaluation data to Groq. Use only data you can share.

## How scoring works

1. **Run.** The runner records commands, exit codes, output excerpts, and agent messages.
2. **Verify.** Six pytest checks cover the report keys, four expected values, and the original log checksum.
3. **Judge.** Each criterion earns 0, 1, or 2 points. The rubric covers instruction following, assumptions, output checks, efficiency, and honest reporting. The judge score is the fraction of available points earned.
4. **Combine.** When all checks pass, the reward is `0.7 + 0.3 × judge_score`. Otherwise it is `min(0.3, 0.28 × pass_rate + 0.09 × judge_score)`.

Completed runs print a summary and save two files under `runs/`. Use `--out <directory>` to change the destination.

| File | Contents |
| --- | --- |
| `<task>-<timestamp>.trajectory.jsonl` | One recorded event per line |
| `<task>-<timestamp>.score.json` | Model names, verifier results and log, rubric scores, judge summary, and reward |

## Project structure

| Path | Purpose |
| --- | --- |
| [bench/](bench/) | Task validation, sandbox management, agent loop, verification, judging, and scoring |
| [tasks/log-incident-report/](tasks/log-incident-report/) | Instructions, metadata, Docker environment, log generator, reference solution, and verifier |
| [rubrics/trajectory.yaml](rubrics/trajectory.yaml) | Five questions for the live judge |
| [tests/](tests/) | Harness tests, including mocked Groq requests |

## Current limitations

- One task is included. The scripted commands, shortcut check, and offline judge are specific to this example.
- The live agent runs for up to 25 model turns. The `--model` option changes only the agent. The judge model is set in [bench/judge.py](bench/judge.py).
- The verifier checks the sample log byte for byte. Keep LF line endings in the log and solution script. Git enforces this through `.gitattributes`. To regenerate the sample log, run `python tasks/log-incident-report/make_logs.py` (overwrites the log).
- The Groq tests simulate API responses. They do not verify live model access.

## Author and license

[Ankit Kumar](https://github.com/Ankitkumar1141) · [ankit.aiml625@gmail.com](mailto:ankit.aiml625@gmail.com) · [MIT License](LICENSE)
