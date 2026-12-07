from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

DIST_DIR = Path(__file__).parent.parent.resolve()


def _verify_isolated_profile(profile: str) -> None:
    """Scaffold an isolated project for profile and verify doctor, sync_tree, and hygiene."""
    with tempfile.TemporaryDirectory() as tmp:
        tpath = Path(tmp) / f"demo_project_{profile}"
        res_init = subprocess.run(
            [
                sys.executable,
                str(DIST_DIR / "bootstrap.py"),
                "init",
                "--target",
                str(tpath),
                "--name",
                "StandaloneDemo",
                "--env",
                "democonda",
                "--profile",
                profile,
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        print(res_init.stdout)
        assert res_init.returncode == 0, f"init ({profile}) failed:\n{res_init.stderr}"

        # Doctor check (14/14)
        res_doc = subprocess.run(
            [
                sys.executable,
                str(DIST_DIR / "bootstrap.py"),
                "doctor",
                "--target",
                str(tpath),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        print(res_doc.stdout)
        assert res_doc.returncode == 0, f"doctor ({profile}) failed:\n{res_doc.stderr}"
        assert "14/14 checks passed." in res_doc.stdout, (
            f"Expected 14/14 checks passed for profile={profile}, got:\n{res_doc.stdout}"
        )

        # Verify CLAUDE.md, rules, ops scripts, and pointer stub
        claude_md = tpath / "CLAUDE.md"
        assert claude_md.read_text(encoding="utf-8") == "@AGENTS.md\n"
        assert (tpath / ".agents" / "rules" / "context-health.md").is_file()
        assert (tpath / ".agents" / "rules" / "graphify.md").is_file()
        assert (tpath / "ops" / "sync_tree.py").is_file()
        assert (tpath / "ops" / "check_repo_hygiene.py").is_file()
        stub_file = (
            tpath
            / ".agents"
            / "skills"
            / "skills-orchestrator"
            / "references"
            / "skills-route.md"
        )
        assert stub_file.is_file() and stub_file.stat().st_size <= 1024

        # Run ops/sync_tree.py inside isolated temp project
        res_sync = subprocess.run(
            [sys.executable, "ops/sync_tree.py"],
            cwd=str(tpath),
            capture_output=True,
            text=True,
            check=False,
        )
        print(res_sync.stdout)
        assert res_sync.returncode == 0, (
            f"sync_tree.py ({profile}) failed:\n{res_sync.stdout}\n{res_sync.stderr}"
        )
        structure_text = (tpath / "docs" / "structure.md").read_text(encoding="utf-8")
        assert "## Directory Tree" in structure_text
        assert "CLAUDE.md" in structure_text

        # Run ops/check_repo_hygiene.py inside isolated temp project
        res_hyg = subprocess.run(
            [sys.executable, "ops/check_repo_hygiene.py"],
            cwd=str(tpath),
            capture_output=True,
            text=True,
            check=False,
        )
        print(res_hyg.stdout)
        assert res_hyg.returncode == 0, (
            f"check_repo_hygiene.py ({profile}) failed:\n{res_hyg.stdout}\n{res_hyg.stderr}"
        )
        assert "Errors: 0" in res_hyg.stdout, (
            f"Expected 'Errors: 0' in hygiene output for profile={profile}:\n{res_hyg.stdout}"
        )


def test_scaffold_core_and_all_profiles() -> None:
    """Verify isolated scaffolding passes 14/14 doctor, sync_tree, and repo hygiene."""
    print(f"Testing isolated install from: {DIST_DIR}")
    for profile in ("core", "all"):
        _verify_isolated_profile(profile)
    print("SUCCESS: Standalone package verified working in 100% isolation.")


if __name__ == "__main__":
    test_scaffold_core_and_all_profiles()
