"""Run the original eight two-decision tasks with production revision-bound refs."""
import json
from paired import main, trial


def revision_trial(run, tool, idx, url, normalize):
    assert not normalize
    if tool != "Retina":
        return trial(run, tool, idx, url, False)
    revisions = []

    def agent(*cmd):
        if cmd == ("snapshot", "-i"):
            data = json.loads(run("observe", "-i", "--json"))["data"]
            revisions.append(data["revision"])
            return data["snapshot"]
        if cmd[0] == "click":
            return run("at", str(revisions[-1]), *cmd)
        return run(*cmd)

    result = trial(agent, tool, idx, url, False)
    result["revisions"] = revisions
    return result


if __name__ == "__main__":
    main(attempt=revision_trial)
