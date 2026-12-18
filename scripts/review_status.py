"""Print archived developer-facing gate states. This is a reader, never a merge check."""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RECEIPTS = {
    "01-missing": "evidence/iteration/missing-review.json",
    "01": "submissions/dev01/gate.json",
    "05": "submissions/dev05/gate.json",
    "06": "submissions/dev06/gate.json",
    "06-approved": "submissions/dev06/approved.json",
    "10": "evaluation/runs/10/final.json",
}


def describe(key):
    path = ROOT / RECEIPTS[key]
    gate = json.loads(path.read_bytes())
    agent = gate.get("agent_review")
    human = gate.get("human_review")
    rows = [f'{key}  {gate["decision"].upper()}  {gate["base_sha"][:8]} -> {gate["head_sha"][:8]}',
            f'原测试 {gate["baseline"]} | 探针 {gate["probe"]} | Agent {agent["decision"] if agent else "缺失"}']
    if gate.get("evidence_error"):
        rows.append("证据缺失或不一致，暂停放行。请补齐当前提交的 agent.json 后重跑门禁。")
    if gate.get("high_risk_files"):
        rows.append("高风险文件 " + ", ".join(gate["high_risk_files"]))
    if gate["probe"] == "block":
        run = json.loads((path.parent / "run/result.json").read_bytes())
        if any(run[k] != gate[k] for k in ("head_sha", "base_sha")):
            raise ValueError("unrelated probe run")
        for case in run["probe"]["cases"]:
            if not case["passed"]:
                code = json.loads(case["response_text"])["error"]["code"]
                rows.append(f'{case["case"]}  预期 {case["expected_code"]}，实收 {code}')
    for finding in (agent or {}).get("findings", []):
        rows.append(f'{finding["file"]}:{finding["line"]}  {finding["severity"]}  {finding["action"]}')
    if human:
        if any(human[k] != gate[k] for k in ("head_sha", "base_sha")):
            raise ValueError("unrelated human approval")
        rows.append(f'{human["reviewer"]}  {human["decision"]}  {human["reason"]}')
    rows.append("原始记录 " + RECEIPTS[key])
    return "\n".join(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=[*RECEIPTS, "all"], default="all", nargs="?")
    key = parser.parse_args().case
    print("\n\n".join(describe(k) for k in (RECEIPTS if key == "all" else [key])))
