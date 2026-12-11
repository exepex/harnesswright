"""Rule questions: the `rule` expectations of a team skill's task cases (doc 12, Rule questions).

A rule question cites rulebook IDs and asks an outcome decided from the output, the request and the world's facts.
One rule: its wording lives in one versioned file per skill, `evals/skills/<skill>/rule-questions.json`, and a case
cites a question by its ID, `{"rule": "S-1"}`, never restating it. The case reads the question from that file
(`expand`), so every case that asks it asks the same words, and the file is part of the case's hash.

The file holds `{"version": N, "questions": {ID: {"rules": [rule IDs], "text", "judged"}}}`: `judged` of the shape
of every expectation's (`cases.EXPECTATION`). Each rule ID is an active rule of the core rulebook (`v2/rules/core`),
read by the rulebook reader. An expanded question is an expectation with the source `{"rule": {"question", "rules",
"version"}}`, a dict like a contract's, so it counts in the pass rate and false done as a contract expectation does
(`verdicts.task_outcome`), and alone it makes the lift and the headroom bar (doc 12); the grader never sees the source
(`grading.UNSHOWN`).

Only a team skill's task cases ask one, by one allow rule (`expand`): an internal world may state harnesswright's
rules itself, a trigger case is not graded, and a skill with no kind gets no label. Standard library only.
"""

import json
import sys
from pathlib import Path

from cases import EXPECTATION, REPO, RULE_QUESTION, CaseError, is_rule_ref as is_ref, is_text, sha256_file

FILE = "rule-questions.json"
CORE = REPO / "v2" / "rules" / "core"  # the layer whose rules a question may cite
SKILLS = REPO / "evals" / "skills"  # each skill's folder, which holds its one file


def active_rules(folder=CORE):
    """The IDs of the active rules of the rulebook layer in `folder`."""
    sys.path.insert(0, str(REPO / "v2" / "build"))
    try:
        import rulebook
    finally:
        sys.path.pop(0)
    try:
        layer = rulebook.read_layer(folder)
    except (OSError, rulebook.RulebookError) as error:
        raise CaseError(f"the rulebook at {folder} cannot be read: {error}") from None
    return {rule_id for rule_id, rule in layer.rules.items() if rule.status == "active"}


def _once(pairs):
    """A JSON object whose keys are each given once, so no question ID is silently given twice."""
    keys = [key for key, _ in pairs]
    if len(set(keys)) < len(keys):
        raise ValueError(f"a key is given twice: {sorted({k for k in keys if keys.count(k) > 1})}")
    return dict(pairs)


def load(path, rules=None):
    """{ID: question} and the version, from the file at `path`, or CaseError naming every problem."""
    path = Path(path)
    try:
        data = json.loads(path.read_bytes().decode("utf-8"), object_pairs_hook=_once)
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise CaseError(f"{path.name}: {error}") from None
    version = data.get("version") if isinstance(data, dict) else None
    if not (isinstance(data, dict) and set(data) == {"version", "questions"} and isinstance(version, int)
            and not isinstance(version, bool) and version >= 1 and isinstance(data["questions"], dict)
            and data["questions"]):
        raise CaseError(f"{path.name}: must be {{version: a whole number from 1, questions: {{ID: question}}}}")
    rules = active_rules() if rules is None else rules
    problems = []
    for qid, question in data["questions"].items():
        if RULE_QUESTION.fullmatch(qid) is None:
            problems.append(f"{qid!r} is not a question ID such as S-1")
        if not (isinstance(question, dict) and set(question) == {"rules", "text", "judged"}
                and is_text(question["text"]) and EXPECTATION["judged"](question["judged"])
                and isinstance(question["rules"], list) and question["rules"]
                and all(isinstance(r, str) for r in question["rules"])):
            problems.append(f"{qid}: must be {{rules: [rule IDs], text, judged}}, judged of an expectation's shape")
            continue
        problems += [f"{qid}: {r} is not an active rule of the core rulebook" for r in question["rules"]
                     if r not in rules]
    if problems:
        raise CaseError(f"{path.name}: " + "; ".join(problems))
    return data["questions"], version


def expand(expectations, skill, team_task, rules=None):
    """(expectations, hashed): each `{"rule": ID}` of `expectations` replaced by its question from the skill's one
    file, `SKILLS/<skill>/rule-questions.json`, and `{FILE: entry}` to hash with the case, empty when it cites none.
    The file is found by the skill's name alone, never by where the case folder lies, so a copy of a case reads the
    same questions. `team_task` is true only for a task case of a skill whose kind is `team` with no internal
    world: the one case allowed to ask one (doc 12)."""
    if not any(is_ref(e) for e in expectations):
        return expectations, {}
    if not team_task:
        raise CaseError(f"only a team skill's task case asks rule questions, and this is not one of {skill}")
    path = SKILLS / skill / FILE
    questions, version = load(path, rules)
    cited = [e["rule"] for e in expectations if is_ref(e)]
    missing = sorted(set(cited) - set(questions))
    if missing or len(set(cited)) < len(cited):
        raise CaseError(f"{FILE} of {skill} has no question {', '.join(missing)}" if missing
                        else "a case cites each rule question once")
    out = []
    for expectation in expectations:
        if is_ref(expectation):
            question = questions[expectation["rule"]]
            expectation = {"text": question["text"], "judged": question["judged"], "source": {"rule": {
                "question": expectation["rule"], "rules": list(question["rules"]), "version": version}}}
        out.append(expectation)
    return out, {FILE: "file " + sha256_file(path)}
