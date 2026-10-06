"""Wipe one swarm project so a requeue is a clean rebuild.

The server derives the project id from md5(title), so resubmitting a title resumes the old
project and keeps every unit it had already approved. After a pipeline fix that is wrong: the
approved units were judged by the old gates and the fix never reaches them. This deletes the
project's rows in every table that has a project_id column and its projects/<pid> directory.

  python swarm/reset_project.py <pid> [<pid> ...]      (server may stay up)
"""
import shutil
import sqlite3
import sys
from pathlib import Path

DB = Path("/workspace/conductor/state.db")
PROJECTS = Path("/workspace/projects")


def reset(pid: str) -> int:
    con = sqlite3.connect(DB)
    n = 0
    for (t,) in con.execute("select name from sqlite_master where type='table'").fetchall():
        cols = [r[1] for r in con.execute(f'pragma table_info("{t}")')]
        key = "project_id" if "project_id" in cols else ("id" if t == "projects" else None)
        if key:
            n += con.execute(f'delete from "{t}" where {key}=?', (pid,)).rowcount
    con.commit()
    con.close()
    shutil.rmtree(PROJECTS / pid, ignore_errors=True)
    # verification records are keyed on file content: a record from an earlier run is stale evidence for a rebuilt project
    shutil.rmtree(Path("/workspace/verification") / pid, ignore_errors=True)
    return n


if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(p, "rows deleted:", reset(p))
