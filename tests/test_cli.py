import json

from opsgym.cli import main


def test_cli_generate_verify_roundtrip(tmp_path, capsys):
    assert main(["families"]) == 0
    assert "order_batching" in capsys.readouterr().out
    assert main(["generate", "cvrp", "--seed", "2", "--difficulty", "easy", "--solve"]) == 0
    task = json.loads(capsys.readouterr().out)
    (tmp_path / "task.json").write_text(json.dumps(task))
    (tmp_path / "answer.txt").write_text(json.dumps(task["reference"]["solution"]))
    assert main(["verify", str(tmp_path / "task.json"), str(tmp_path / "answer.txt")]) == 0
    score = json.loads(capsys.readouterr().out)
    assert score["optimal"] and score["reward"] == 1.0
    assert main(["export", "--split", "dev", "--n", "1", "--families", "knapsack", "--difficulties", "easy",
                 "--out", str(tmp_path / "x.jsonl")]) == 0
    assert len((tmp_path / "x.jsonl").read_text().splitlines()) == 1
