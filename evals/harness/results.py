"""Round results: what `evals/results/<skill>.json` keeps of a finished round (doc 11, Store), so that the label of
each skill on each host can be checked against the round's archive.

One rule: a results entry is a copy, never a new judgement. For each skill the round labelled, it keeps the round's
label file entry for every host whole (`labels.py`), with the file's reference host, price date and thresholds, and
what names the round exactly: its name, attempt, commit, the sha256 of its manifest, the measuring kit its manifest
hashed, the hosts its probe gate passed (`ran`), the skill's hash and its previous version's (`skill_sha256`,
`previous_sha256`), the setup the label file recorded (`setup`, `setups.py`), whether the round lists the skill as
shipped (`shipped`, as the label file decides it, `labels.shipped`, or null when it does not; never decided here),
the skill's share of the round's grader agreement (`agreement`, `agreement.questions`: its bar, its own questions
and those named for rewriting; the round's `overall` spans every skill, so it stays in the label file, as splitting
it would be a new count), and the file name and sha256 of the round's store archive. The archive must hold the round's
store folder exactly, so anyone with it recomputes each label with `labels.py` at the round's commit. A round is
read only when its last attempt passed every gate and the kit check of that attempt named the manifest's own kit.

- `entries(folder, archive)`: {skill: entry} for the finished round stored in `folder`, archived in `archive`.
- `merge(current, skill, entry)`: the results file `current` (or None) with `entry` in it. An entry for the same
  round is replaced; other rounds are kept, each listed apart, never combined. Labels from the phase 2 runner stay,
  under `phase_2_runner`, for each host no round of this harness has run yet.
- `compared(rounds)`: the one place that compares rounds (doc 12, One setup). Each round is set beside the round
  before it: the same setup when their fingerprints match; otherwise "not comparable: setup changed", naming the
  parts that changed (`setups.changed`); and "unknown" when either recorded no setup, as entries written before
  setups were recorded do. The results file keeps the list (`compared`), and `rounds.py results` prints it.
- `verified(data)`: the last round whose reference host's label is `verified`, with the skill hash it recorded, or
  None for that hash when the entry was written before skill hashes were recorded: unknown, never guessed.
- `backfill(entry, skill, archive)`: an entry written before skill hashes were recorded, with them filled from the
  manifest its own archive holds, the one source `entries` reads them from (`_hashes`), and `backfilled` naming
  the archive, the manifest and the field each came from. `backfill_problems` checks them against that archive.
- `write(path, data)`: the results file, one line per field of each host entry, so a round stays short.

Standard library only.
"""

import hashlib
import json
import tarfile
from pathlib import Path

import endings
import remakes
import setups


HASHED = {"skill_sha256": "skills", "previous_sha256": "previous"}  # entry field: the manifest part it copies


class ResultsError(ValueError):
    """The round is not a finished round this module can copy. Nothing is written."""


def _read(path):
    try:
        return json.loads(Path(path).read_bytes())
    except (OSError, ValueError) as error:
        raise ResultsError(f"{path}: cannot be read: {error}") from None


def _sha256(path):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def finished(folder):
    """The paths of the round's last attempt record and its label file. That attempt must be the round's result
    (`remakes.final`): it passed every gate, the label gate among them, and owes no remake."""
    attempts = endings.attempts(Path(folder, "attempts"))  # in the order they started
    if not attempts:
        raise ResultsError(f"{folder}: the round has no attempt")
    if not remakes.final(_read(attempts[-1]), attempts[-1].stem):
        raise ResultsError(f"{attempts[-1]}: the last attempt did not pass every gate through the label gate, or it "
                           f"owes a remake")
    return attempts[-1], Path(folder, "labels", attempts[-1].name)


def _folder_files(folder):
    """{path in the round's folder: sha256} of every file under `folder`. A link is refused."""
    found = {}
    for path in sorted(folder.rglob("*")):
        if path.is_symlink():
            raise ResultsError(f"{path}: a round's store holds no links")
        if path.is_file():
            found[path.relative_to(folder).as_posix()] = _sha256(path)
    return found


def _archive_files(archive, round_name):
    """{path in the round's folder: sha256} of every file the tar file `archive` holds under `<round>/`."""
    found = {}
    try:
        with tarfile.open(archive) as tar:
            for member in tar.getmembers():
                inside = member.name.startswith(f"{round_name}/") or member.name == round_name
                if not inside or not (member.isfile() or member.isdir()):
                    raise ResultsError(f"{archive}: {member.name} is not a file or folder of round {round_name}")
                if member.isfile():
                    digest, handle = hashlib.sha256(), tar.extractfile(member)
                    for block in iter(lambda: handle.read(1 << 20), b""):
                        digest.update(block)
                    found[member.name[len(round_name) + 1:]] = digest.hexdigest()
    except (OSError, tarfile.TarError) as error:
        raise ResultsError(f"{archive}: not the archive of round {round_name}: {error}") from None
    return found


def entries(folder, archive):
    """{skill: results entry} of the finished round in `folder`, whose store archive is the tar file `archive`.

    One rule: the archive holds the round's store folder exactly, every file with the same bytes and no other, so
    the archive named holds everything that recomputes each label (its runs, checks and grades too)."""
    folder, archive = Path(folder), Path(archive)
    attempt_path, labels_path = finished(folder)
    try:
        manifest = (folder / "manifest.json").read_bytes()
        record, attempt, labels = json.loads(manifest), _read(attempt_path), _read(labels_path)
    except (OSError, ValueError) as error:
        raise ResultsError(f"{folder}: a round file cannot be read: {error}") from None
    kit = next(g for g in attempt["gates"] if g["gate"] == "kit check")["outcome"].get("approved")
    if kit != record["kit"]:
        raise ResultsError(f"{folder}: its kit check named kit {kit}, not the manifest's {record['kit']}")
    held, archived = _folder_files(folder), _archive_files(archive, record["round"])
    differ = sorted(set(held) ^ set(archived) | {p for p in set(held) & set(archived) if held[p] != archived[p]})
    if differ:
        raise ResultsError(f"{archive}: not round {record['round']}'s store folder byte for byte; "
                           f"{len(differ)} file(s) missing or changed, such as {', '.join(differ[:3])}")
    ran = next(g for g in attempt["gates"] if g["gate"] == "probe")["outcome"]["passed"]  # the hosts it ran
    common = {"round": record["round"], "attempt": labels["attempt"], "commit": labels["commit"],
              "manifest_sha256": hashlib.sha256(manifest).hexdigest(), "kit": record["kit"], "ran": ran,
              "archive": {"file": archive.name, "sha256": _sha256(archive)},
              **{key: labels[key] for key in ("reference", "prices", "thresholds")}}
    own = {skill: {**_hashes(record, skill), "setup": labels.get("setups", {}).get(skill),
                   "shipped": labels.get("shipped", {}).get(skill)} for skill in labels["skills"]}
    if "agreement" in labels:  # a label file written before it reported agreement has none
        for skill in own:
            own[skill]["agreement"] = _share(labels["agreement"], skill)
    return {skill: {**common, **own[skill], "hosts": hosts} for skill, hosts in sorted(labels["skills"].items())}


def _share(report, skill):
    """The part of the round's agreement `report` (`agreement.questions`) that names `skill`'s questions, copied."""
    mine = sorted(question for question in report["questions"] if question.startswith(f"{skill}/"))
    return {"threshold": report["threshold"], "questions": {q: report["questions"][q] for q in mine},
            "rewrite": [question for question in report["rewrite"] if question in mine]}


def _hashes(record, skill):
    """{"skill_sha256", "previous_sha256"} of `skill` as the round manifest `record` states them, None when it
    states none: the one place results read skill hashes from."""
    return {key: record.get(part, {}).get(skill, {}).get("sha256") for key, part in HASHED.items()}


def _archived_manifest(entry, archive):
    """The manifest `archive` holds for the round of `entry`, once the archive and the manifest are the entry's own:
    the archive's name and sha256, and the manifest's sha256, are what the entry records."""
    archive = Path(archive)
    if archive.name != entry["archive"]["file"] or _sha256(archive) != entry["archive"]["sha256"]:
        raise ResultsError(f"{archive}: not the archive {entry['archive']['file']} that round {entry['round']} names")
    member = f"{entry['round']}/manifest.json"
    try:
        with tarfile.open(archive) as tar:
            data = tar.extractfile(tar.getmember(member)).read()
    except (OSError, KeyError, tarfile.TarError) as error:
        raise ResultsError(f"{archive}: holds no readable {member}: {error}") from None
    if hashlib.sha256(data).hexdigest() != entry["manifest_sha256"]:
        raise ResultsError(f"{archive}: {member} is not the manifest round {entry['round']} records")
    return json.loads(data), member


def backfill(entry, skill, archive):
    """`entry`, written before results recorded skill hashes, with them filled from its own archive (see the
    module). An entry that holds them already is refused: a backfill never changes a recorded value."""
    if any(key in entry for key in HASHED):
        raise ResultsError(f"round {entry['round']} already records skill hashes; a backfill fills only missing ones")
    record, member = _archived_manifest(entry, archive)
    where = {key: f"{part}.{skill}.sha256" for key, part in HASHED.items()}
    return {**entry, **_hashes(record, skill),
            "backfilled": {"archive": entry["archive"]["file"], "manifest": member, "fields": where}}


def backfill_problems(entry, skill, archive):
    """[] when each hash `backfill` filled in `entry` is what its archive's manifest states, else what differs."""
    try:
        record, member = _archived_manifest(entry, archive)
    except ResultsError as error:
        return [str(error)]
    return [f"round {entry['round']}: {key} is {entry.get(key)}, but {member} states {value}"
            for key, value in _hashes(record, skill).items() if entry.get(key) != value]


def order(entry):
    """Rounds in the order they were run: by name, its trailing number read as a number (x-8 before x-10). A plan
    keeps name order run order (`versions.ordered`)."""
    stem, _, number = entry["round"].rpartition("-")
    return (stem, int(number)) if number.isdigit() else (entry["round"], -1)


def merge(current, skill, entry):
    """The results file of `skill` with `entry` in it (see the module)."""
    current = current or {}
    if current and current.get("skill", current.get("skill_name")) != skill:
        raise ResultsError(f"the results file is not {skill}'s")
    rounds = [r for r in current.get("rounds", []) if r["round"] != entry["round"]] + [entry]
    rounds.sort(key=order)
    old = current.get("phase_2_runner", current.get("hosts", []))  # the phase 2 runner's own format
    measured = {host for r in rounds for host in r["ran"]}  # a host the round planned but did not run keeps it
    data = {"skill": skill, "rounds": rounds, "compared": compared(rounds)}
    kept = [h for h in old if h["host"] not in measured]
    return {**data, "phase_2_runner": kept} if kept else data


def compared(rounds):
    """One line for each round after the first, set beside the round before it (see the module)."""
    found = []
    for before, after in zip(rounds, rounds[1:]):
        pair = f"{after['round']} beside {before['round']}"
        missing = [r["round"] for r in (before, after) if not r.get("setup")]
        if missing:
            found.append(f"{pair}: unknown: {', '.join(missing)} recorded no setup")
        elif before["setup"]["fingerprint"] == after["setup"]["fingerprint"]:
            found.append(f"{pair}: same setup")
        else:
            parts = ", ".join(setups.changed(before["setup"], after["setup"]))
            found.append(f"{pair}: not comparable: setup changed: {parts}")
    return found


def verified(data):
    """{"round", "sha256"} of the last round of the results `data` whose reference host is `verified`, or None. An
    entry with no skill hash gives None for it, and says why: unknown, never guessed."""
    for entry in reversed((data or {}).get("rounds", [])):
        if entry["hosts"].get(entry.get("reference"), {}).get("label") == "verified":
            if entry.get("skill_sha256") is None:
                return {"round": entry["round"], "sha256": None,
                        "unknown": "the entry was written before results recorded the skill's hash"}
            return {"round": entry["round"], "sha256": entry["skill_sha256"]}
    return None


def recorded(results_dir, skill):
    """The results file of `skill` in `results_dir`, or None when it has none."""
    path = Path(results_dir) / f"{skill}.json"
    return _read(path) if path.exists() else None


def write(path, data):
    """Write `data` with each host entry's fields one to a line."""
    lines = ["{", f'  "skill": {json.dumps(data["skill"])},', '  "rounds": [']
    for n, entry in enumerate(data["rounds"]):
        lines.append("    {")
        for key in ("round", "attempt", "commit", "manifest_sha256", "kit", "ran", "archive", "not_run", "reference",
                    "prices", "thresholds", "skill_sha256", "previous_sha256", "setup", "shipped", "agreement",
                    "backfilled"):
            if key not in entry:  # `not_run` only before situations were labelled; the last five only once recorded
                continue
            lines.append(f"      {json.dumps(key)}: {json.dumps(entry[key], sort_keys=True)},")
        lines.append('      "hosts": {')
        for m, (host, fields) in enumerate(sorted(entry["hosts"].items())):
            lines.append(f"        {json.dumps(host)}: {{")
            body = [f"          {json.dumps(k)}: {json.dumps(v, sort_keys=True)}" for k, v in sorted(fields.items())]
            lines.append(",\n".join(body))
            lines.append("        }" + ("," if m < len(entry["hosts"]) - 1 else ""))
        lines.append("      }")
        lines.append("    }" + ("," if n < len(data["rounds"]) - 1 else ""))
    tail = [f"  {json.dumps(key)}: {json.dumps(data[key], sort_keys=True)}" for key in ("compared", "phase_2_runner")
            if key in data]
    lines += ["  ]" + ("," if tail else ""), *[line + "," for line in tail[:-1]], *tail[-1:], "}"]
    text = "\n".join(lines) + "\n"
    if json.loads(text) != data:  # the layout never changes what is written
        raise ResultsError(f"{path}: the written layout does not read back as the results")
    Path(path).write_text(text)
    return path


def publish(folder, archive, results_dir):
    """Merge the round in `folder` into each labelled skill's results file in `results_dir`. Return the paths."""
    written = []
    for skill, entry in entries(folder, archive).items():
        written.append(write(Path(results_dir) / f"{skill}.json", merge(recorded(results_dir, skill), skill, entry)))
    return written
