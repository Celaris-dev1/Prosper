"""The store changelog: version history read from git, signed with the index."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from conductor.packs import changelog, signing, store

pytestmark = pytest.mark.skipif(not shutil.which("git"), reason="needs git")


def git(repo, *a):
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t", *a], check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q")
    d = tmp_path / "packs" / "demo"; d.mkdir(parents=True)
    def commit(version, msg, body="x"):
        (d / "pack.json").write_text(json.dumps({"id": "demo", "version": version})); (d / "data.txt").write_text(body)
        git(tmp_path, "add", "-A"); git(tmp_path, "commit", "-q", "-m", msg)
    commit("1.0.0", "first release")
    commit("1.0.1", "fix the menu", "y"); commit("1.0.1", "polish the menu text", "z")      # two commits at one version
    commit("1.1.0", "add a second level", "w")
    (tmp_path / "other.txt").write_text("unrelated"); git(tmp_path, "add", "-A"); git(tmp_path, "commit", "-q", "-m", "unrelated change")
    return d


def test_history_is_grouped_by_version_newest_first_and_ignores_unrelated_commits(repo):
    log = changelog.for_pack(repo)
    assert [e["version"] for e in log] == ["1.1.0", "1.0.1", "1.0.0"]
    assert log[0]["summary"] == "add a second level" and log[1]["changes"] == 2 and log[1]["summary"] == "polish the menu text"
    assert all(e["at"] > 1_600_000_000 for e in log)
    assert [e["version"] for e in changelog.for_pack(repo, limit=2)] == ["1.1.0", "1.0.1"]


def test_no_git_history_gives_an_empty_list_not_an_error(tmp_path):
    (tmp_path / "pack.json").write_text("{}")
    assert changelog.for_pack(tmp_path) == []


def test_the_changelog_is_part_of_the_signed_index(repo):
    keys = signing.keygen()
    m = {"id": "demo", "name": "Demo", "kind": "template", "engine": "phaser", "version": "1.1.0", "verified": {"level": "gated"}}
    idx = store.build_index([m], keys[0], changelogs={"demo": changelog.for_pack(repo)})
    assert idx["packs"][0]["changelog"][0]["version"] == "1.1.0" and store.verify_index(idx, keys[1])["ok"]
    idx["packs"][0]["changelog"][0]["summary"] = "free lunch"
    assert not store.verify_index(idx, keys[1])["ok"], "editing the changelog after signing must break the signature"
    assert "changelog" not in store.build_index([m])["packs"][0]
