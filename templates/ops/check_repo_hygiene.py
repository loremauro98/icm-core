"""
ops/check_repo_hygiene.py

Fast, stdlib-only repository hygiene gate for ICM architecture invariants:
1. AGENTS.md and docs/structure.md byte caps.
2. Relative markdown link integrity across AGENTS.md, **/CONTEXT.md,
   planning/BOARD.md, and .agents/skills/**/SKILL.md.
3. Hardcoded repository file:/// URL detection in CONTEXT.md files.
4. Skill parity across .agents/skills/, skills-route/SKILL.md,
   docs/CUSTOM_SKILLS.md, and the skills-route.md pointer stub cap.
5. Top-level src/ and ops/ CONTEXT.md coverage with configurable exemptions.
6. Soft size warnings for oversized CONTEXT.md files (enforced under --strict).
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from collections.abc import Iterable, Mapping
from collections.abc import Set as AbstractSet
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import unquote, urlparse

MAX_AGENTS_MD_BYTES = 18_000
MAX_STRUCTURE_MD_BYTES = 100_000
MAX_SKILLS_ROUTE_STUB_BYTES = 1_024
WARN_CONTEXT_MD_BYTES = 20_000

EXEMPT_SRC_DIRS = frozenset({"tests"})
EXEMPT_OPS_DIRS = frozenset({"tests"})
EXEMPT_TOP_DIRS: dict[str, frozenset[str]] = {
    "src": EXEMPT_SRC_DIRS,
    "ops": EXEMPT_OPS_DIRS,
}
SKIP_TREE_DIRS = frozenset(
    {
        ".git",
        ".claude",
        "node_modules",
        "__pycache__",
        ".pytest_cache",
        ".ruff_cache",
        "graphify-out",
        "OLD",
        ".venv",
        "venv",
    }
)

EXTERNAL_URL_SCHEMES = (
    "http://",
    "https://",
    "mailto:",
    "javascript:",
    "data:",
    "tel:",
    "conversation://",
    "sidecar://",
)
FILE_URL_RE = re.compile(r"file://[^\s)>\]\"'`]+", re.IGNORECASE)
FENCE_OPEN_RE = re.compile(r"^\s*(`{3,}|~{3,})(.*)$")
FRONTMATTER_RE = re.compile(
    r"^\ufeff?---\s*\r?\n(.*?)\r?\n(?:---|\.\.\.)(?:\s*$|\s*\r?\n)", re.DOTALL
)
FRONTMATTER_NAME_RE = re.compile(r"^\s*name\s*:\s*(.+?)\s*$", re.MULTILINE)


@dataclass(frozen=True)
class HygieneIssue:
    """Single hygiene error or warning tied to a repository path and line."""

    severity: str
    check: str
    path: str
    line: int
    message: str

    def format_line(self) -> str:
        """Render issue in standard `[SEVERITY] file:line -> message` format."""
        return f"  [{self.severity}] {self.path}:{self.line} -> {self.message}"


@dataclass(frozen=True)
class HygieneReport:
    """Aggregated hygiene scan results and summary counts."""

    root: Path
    issues: list[HygieneIssue]
    files_scanned: int
    links_checked: int
    context_files_checked: int
    skills_checked: int

    @property
    def errors(self) -> list[HygieneIssue]:
        """Return all error-severity issues."""
        return [issue for issue in self.issues if issue.severity == "ERROR"]

    @property
    def warnings(self) -> list[HygieneIssue]:
        """Return all warning-severity issues."""
        return [issue for issue in self.issues if issue.severity == "WARN"]

    def exit_code(self, strict: bool = False) -> int:
        """Return 0 when clean, or 1 when errors (or warnings under strict) exist."""
        if self.errors:
            return 1
        if strict and self.warnings:
            return 1
        return 0


def _rel_posix(path: Path, root: Path) -> str:
    """Return a POSIX relative path string from root."""
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _walk_named_files(
    base_dir: Path,
    target_filename: str,
    skip_dirs: AbstractSet[str],
) -> list[Path]:
    """Recursively collect files matching target_filename while pruning skip_dirs."""
    if not base_dir.is_dir():
        return []
    matches: list[Path] = []
    for dirpath, dirnames, filenames in os.walk(base_dir, followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if d not in skip_dirs)
        if target_filename in filenames:
            matches.append(Path(dirpath) / target_filename)
    return sorted(matches)


def _strip_inline_code(line: str) -> str:
    """Replace inline backtick code spans with spaces of equal length."""
    out: list[str] = []
    idx = 0
    length = len(line)
    while idx < length:
        if line[idx] == "`":
            end_ticks = idx
            while end_ticks < length and line[end_ticks] == "`":
                end_ticks += 1
            ticks = line[idx:end_ticks]
            close = line.find(ticks, end_ticks)
            if close != -1:
                span_len = close + len(ticks) - idx
                out.append(" " * span_len)
                idx = close + len(ticks)
                continue
            out.append(ticks)
            idx = end_ticks
            continue
        out.append(line[idx])
        idx += 1
    return "".join(out)


def _iter_non_code_lines(text: str) -> Iterable[tuple[int, str]]:
    """Yield (1-based line_no, line_without_code) skipping fenced code blocks."""
    fence_char: str | None = None
    fence_len = 0
    for lineno, raw_line in enumerate(text.splitlines(), 1):
        if fence_char is None:
            match = FENCE_OPEN_RE.match(raw_line)
            if match and not (match.group(1).startswith("`") and "`" in match.group(2)):
                fence_char = match.group(1)[0]
                fence_len = len(match.group(1))
                continue
            yield lineno, _strip_inline_code(raw_line)
        else:
            stripped = raw_line.lstrip()
            close_re = re.compile(rf"^{re.escape(fence_char)}{{{fence_len},}}\s*$")
            if close_re.match(stripped):
                fence_char = None
                fence_len = 0


def _find_matching_bracket(line: str, open_idx: int) -> int:
    """Find matching `]` for `[` at open_idx, allowing one level of balanced brackets."""
    depth = 1
    idx = open_idx + 1
    while idx < len(line):
        ch = line[idx]
        if ch == "\\" and idx + 1 < len(line):
            idx += 2
            continue
        if ch == "[":
            depth += 1
        elif ch == "]":
            depth -= 1
            if depth == 0:
                return idx
        idx += 1
    return -1


def _find_matching_paren(line: str, open_idx: int) -> int:
    """Find matching `)` for `(` at open_idx, handling nested parentheses."""
    depth = 1
    idx = open_idx + 1
    while idx < len(line):
        ch = line[idx]
        if ch == "\\" and idx + 1 < len(line):
            idx += 2
            continue
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return idx
        idx += 1
    return -1


def _clean_link_destination(raw_dest: str) -> str:
    """Extract the URL/path portion from a markdown link destination."""
    dest = raw_dest.strip()
    if not dest:
        return ""
    if dest.startswith("<") and ">" in dest:
        return dest[1 : dest.index(">")].strip()
    return dest.split()[0]


def _extract_markdown_links(line: str) -> list[str]:
    """Extract link destinations from `[text](dest)` occurrences on a single line."""
    destinations: list[str] = []
    idx = 0
    length = len(line)
    while idx < length:
        if line[idx] == "\\" and idx + 1 < length:
            idx += 2
            continue
        if line[idx] == "[":
            close_bracket = _find_matching_bracket(line, idx)
            if (
                close_bracket != -1
                and close_bracket + 1 < length
                and line[close_bracket + 1] == "("
            ):
                close_paren = _find_matching_paren(line, close_bracket + 1)
                if close_paren != -1:
                    dest = _clean_link_destination(line[close_bracket + 2 : close_paren])
                    if dest:
                        destinations.append(dest)
                    idx = close_paren + 1
                    continue
        idx += 1
    return destinations


def _file_url_to_path(url: str) -> Path | None:
    """Convert a file:// URL into a local Path when possible."""
    parsed = urlparse(url)
    if parsed.scheme.lower() != "file":
        return None
    raw_path = unquote(parsed.path)
    if parsed.netloc and parsed.netloc.lower() != "localhost":
        raw_path = f"//{parsed.netloc}{raw_path}"
    elif re.match(r"^/[A-Za-z]:", raw_path):
        raw_path = raw_path[1:]
    if not raw_path:
        return None
    return Path(raw_path)


def _is_repo_file_url(url: str, root: Path) -> bool:
    """Return True if a file:// URL resolves inside the repository root."""
    parsed = urlparse(url)
    if parsed.scheme.lower() != "file":
        return False
    local_path = _file_url_to_path(url)
    if local_path is None:
        return False
    try:
        return local_path.resolve().is_relative_to(root.resolve())
    except (OSError, ValueError):
        return False


def _check_file_byte_cap(
    root: Path,
    rel_path: str,
    max_bytes: int,
    *,
    severity: str = "ERROR",
    check: str = "byte-cap",
    require_exists: bool = True,
) -> list[HygieneIssue]:
    """Check that a file exists (if required) and does not exceed max_bytes."""
    target = root / rel_path
    if not target.is_file():
        if require_exists:
            return [
                HygieneIssue(
                    severity, check, rel_path, 1, f"Missing required file {rel_path}"
                )
            ]
        return []
    size = target.stat().st_size
    if size > max_bytes:
        return [
            HygieneIssue(
                severity,
                check,
                rel_path,
                1,
                f"File size {size:,} bytes exceeds cap of {max_bytes:,} bytes",
            )
        ]
    return []


def _collect_link_targets(root: Path, skip_dirs: AbstractSet[str]) -> list[Path]:
    """Gather markdown files covered by relative link verification."""
    targets: list[Path] = []
    for fixed_rel in ("AGENTS.md", "planning/BOARD.md"):
        candidate = root / fixed_rel
        if candidate.is_file():
            targets.append(candidate)
    targets.extend(_walk_named_files(root, "CONTEXT.md", skip_dirs))
    targets.extend(_walk_named_files(root / ".agents" / "skills", "SKILL.md", skip_dirs))

    deduped: list[Path] = []
    seen: set[Path] = set()
    for path in targets:
        resolved = path.resolve()
        if resolved not in seen:
            seen.add(resolved)
            deduped.append(path)
    return sorted(deduped, key=lambda p: _rel_posix(p, root))


def _validate_link_target(
    dest: str,
    *,
    filepath: Path,
    rel_path: str,
    lineno: int,
    root: Path,
    is_context_md: bool,
) -> HygieneIssue | None:
    """Validate a single markdown link destination relative to filepath."""
    low = dest.lower()
    if low.startswith("file://"):
        if is_context_md or not _is_repo_file_url(dest, root):
            return None
        local_target = _file_url_to_path(dest)
        if local_target is None or not local_target.exists():
            return HygieneIssue(
                "ERROR",
                "broken-link",
                rel_path,
                lineno,
                f"Broken repository file URL '{dest}'",
            )
        return None

    if low.startswith(EXTERNAL_URL_SCHEMES) or dest.startswith("#"):
        return None

    path_part = unquote(dest.split("#", 1)[0].split("?", 1)[0]).strip()
    if not path_part:
        return None

    if not (filepath.parent / path_part).resolve().exists():
        return HygieneIssue(
            "ERROR",
            "broken-link",
            rel_path,
            lineno,
            f"Broken relative link '{dest}'",
        )
    return None


def _check_markdown_links_and_file_urls(
    root: Path,
    skip_dirs: AbstractSet[str],
) -> tuple[list[HygieneIssue], int, int]:
    """Check relative markdown links and hardcoded CONTEXT.md file:/// links."""
    issues: list[HygieneIssue] = []
    files = _collect_link_targets(root, skip_dirs)
    links_checked = 0

    for filepath in files:
        rel_path = _rel_posix(filepath, root)
        is_context_md = filepath.name == "CONTEXT.md"
        text = filepath.read_text(encoding="utf-8", errors="replace")

        for lineno, clean_line in _iter_non_code_lines(text):
            if is_context_md:
                for url_match in FILE_URL_RE.finditer(clean_line):
                    url = url_match.group(0)
                    if _is_repo_file_url(url, root):
                        issues.append(
                            HygieneIssue(
                                "ERROR",
                                "hardcoded-file-url",
                                rel_path,
                                lineno,
                                f"Hardcoded repository file URL '{url}'; use a relative link",
                            )
                        )

            for dest in _extract_markdown_links(clean_line):
                links_checked += 1
                issue = _validate_link_target(
                    dest,
                    filepath=filepath,
                    rel_path=rel_path,
                    lineno=lineno,
                    root=root,
                    is_context_md=is_context_md,
                )
                if issue is not None:
                    issues.append(issue)

    return issues, len(files), links_checked


def _strip_frontmatter(text: str) -> tuple[str | None, int | None, str]:
    """Return (frontmatter_name, name_line, markdown_body) for a SKILL.md document."""
    match = FRONTMATTER_RE.match(text)
    if not match:
        return None, None, text
    fm_block = match.group(1)
    body = text[match.end() :]
    name_match = FRONTMATTER_NAME_RE.search(fm_block)
    if not name_match:
        return None, None, body

    raw_val = name_match.group(1).strip()
    if (raw_val.startswith('"') and raw_val.endswith('"')) or (
        raw_val.startswith("'") and raw_val.endswith("'")
    ):
        name_val = raw_val[1:-1].strip()
    else:
        name_val = raw_val.split("#", 1)[0].strip()

    # Line 1 is `---`; count newlines before name_match inside frontmatter.
    name_line = 2 + fm_block[: name_match.start()].count("\n")
    return name_val, name_line, body


def _is_skill_referenced(skill_name: str, text: str) -> bool:
    """Return True if skill_name appears as an exact backticked token or SKILL.md link."""
    escaped = re.escape(skill_name)
    token_re = re.compile(rf"`{escaped}`|(?:^|[/(]){escaped}/SKILL\.md")
    return bool(token_re.search(text))


def _check_skill_parity(
    root: Path,
    *,
    max_stub_bytes: int,
    skip_dirs: AbstractSet[str],
) -> tuple[list[HygieneIssue], int]:
    """Verify SKILL.md frontmatter, skills-route routing, CUSTOM_SKILLS registry, and stub cap."""
    issues: list[HygieneIssue] = []
    skills_dir = root / ".agents" / "skills"
    if not skills_dir.is_dir():
        return [
            HygieneIssue(
                "ERROR",
                "skill-parity",
                ".agents/skills",
                1,
                "Missing .agents/skills/ directory",
            )
        ], 0

    skill_subdirs = sorted(
        d for d in skills_dir.iterdir() if d.is_dir() and d.name not in skip_dirs
    )

    router_path = skills_dir / "skills-route" / "SKILL.md"
    router_body = ""
    if not router_path.is_file():
        issues.append(
            HygieneIssue(
                "ERROR",
                "skill-parity",
                ".agents/skills/skills-route/SKILL.md",
                1,
                "Missing skills-route/SKILL.md",
            )
        )
    else:
        _, _, router_body = _strip_frontmatter(
            router_path.read_text(encoding="utf-8", errors="replace")
        )

    registry_path = root / "docs" / "CUSTOM_SKILLS.md"
    registry_text = ""
    if not registry_path.is_file():
        issues.append(
            HygieneIssue(
                "ERROR",
                "skill-parity",
                "docs/CUSTOM_SKILLS.md",
                1,
                "Missing docs/CUSTOM_SKILLS.md",
            )
        )
    else:
        registry_text = registry_path.read_text(encoding="utf-8", errors="replace")

    for skill_dir in skill_subdirs:
        skill_name = skill_dir.name
        skill_md = skill_dir / "SKILL.md"
        rel_skill_md = f".agents/skills/{skill_name}/SKILL.md"
        if not skill_md.is_file():
            issues.append(
                HygieneIssue(
                    "ERROR",
                    "skill-parity",
                    f".agents/skills/{skill_name}",
                    1,
                    f"Skill directory '{skill_name}' is missing SKILL.md",
                )
            )
            continue

        fm_name, fm_line, _ = _strip_frontmatter(
            skill_md.read_text(encoding="utf-8", errors="replace")
        )
        if fm_name is None:
            issues.append(
                HygieneIssue(
                    "ERROR",
                    "skill-parity",
                    rel_skill_md,
                    1,
                    f"Missing YAML frontmatter 'name' matching '{skill_name}'",
                )
            )
        elif fm_name != skill_name:
            issues.append(
                HygieneIssue(
                    "ERROR",
                    "skill-parity",
                    rel_skill_md,
                    fm_line or 1,
                    f"YAML frontmatter name '{fm_name}' does not match folder '{skill_name}'",
                )
            )

        if router_path.is_file() and not _is_skill_referenced(skill_name, router_body):
            issues.append(
                HygieneIssue(
                    "ERROR",
                    "skill-parity",
                    ".agents/skills/skills-route/SKILL.md",
                    1,
                    f"Skill '{skill_name}' is not routed in skills-route/SKILL.md",
                )
            )

        if registry_path.is_file() and not _is_skill_referenced(skill_name, registry_text):
            issues.append(
                HygieneIssue(
                    "ERROR",
                    "skill-parity",
                    "docs/CUSTOM_SKILLS.md",
                    1,
                    f"Skill '{skill_name}' is not listed in docs/CUSTOM_SKILLS.md",
                )
            )

    issues.extend(
        _check_file_byte_cap(
            root,
            ".agents/skills/skills-orchestrator/references/skills-route.md",
            max_stub_bytes,
            severity="ERROR",
            check="skill-parity",
        )
    )

    return issues, len(skill_subdirs)


def _check_top_dir_context_coverage(
    root: Path,
    exempt_top_dirs: Mapping[str, AbstractSet[str]],
    skip_dirs: AbstractSet[str],
) -> list[HygieneIssue]:
    """Verify every non-exempt immediate subdirectory of src/ and ops/ has CONTEXT.md."""
    issues: list[HygieneIssue] = []
    for parent_name in ("src", "ops"):
        parent_dir = root / parent_name
        if not parent_dir.is_dir():
            continue
        exempt = set(exempt_top_dirs.get(parent_name, frozenset())) | set(skip_dirs)
        for child in sorted(parent_dir.iterdir()):
            if not child.is_dir() or child.name in exempt:
                continue
            if not (child / "CONTEXT.md").is_file():
                issues.append(
                    HygieneIssue(
                        "ERROR",
                        "context-coverage",
                        f"{parent_name}/{child.name}",
                        1,
                        f"Top-level directory '{parent_name}/{child.name}' is missing CONTEXT.md",
                    )
                )
    return issues


def _check_context_size_warnings(
    root: Path,
    *,
    warn_context_md_bytes: int,
    skip_dirs: AbstractSet[str],
) -> tuple[list[HygieneIssue], int]:
    """Emit soft warnings for any active CONTEXT.md exceeding warn_context_md_bytes."""
    context_files = _walk_named_files(root, "CONTEXT.md", skip_dirs)
    warnings: list[HygieneIssue] = []
    for ctx_path in context_files:
        size = ctx_path.stat().st_size
        if size > warn_context_md_bytes:
            warnings.append(
                HygieneIssue(
                    "WARN",
                    "context-size",
                    _rel_posix(ctx_path, root),
                    1,
                    (
                        f"CONTEXT.md size {size:,} bytes exceeds soft limit "
                        f"of {warn_context_md_bytes:,} bytes"
                    ),
                )
            )
    return warnings, len(context_files)


def run_hygiene_checks(
    root: Path,
    *,
    max_agents_md_bytes: int = MAX_AGENTS_MD_BYTES,
    max_structure_md_bytes: int = MAX_STRUCTURE_MD_BYTES,
    max_skills_route_stub_bytes: int = MAX_SKILLS_ROUTE_STUB_BYTES,
    warn_context_md_bytes: int = WARN_CONTEXT_MD_BYTES,
    exempt_top_dirs: Mapping[str, AbstractSet[str]] = EXEMPT_TOP_DIRS,
    skip_dirs: AbstractSet[str] = SKIP_TREE_DIRS,
) -> HygieneReport:
    """Execute all repository hygiene checks rooted at root and return a HygieneReport."""
    resolved_root = root.resolve()
    issues: list[HygieneIssue] = []

    issues.extend(_check_file_byte_cap(resolved_root, "AGENTS.md", max_agents_md_bytes))
    issues.extend(
        _check_file_byte_cap(resolved_root, "docs/structure.md", max_structure_md_bytes)
    )

    link_issues, files_scanned, links_checked = _check_markdown_links_and_file_urls(
        resolved_root, skip_dirs
    )
    issues.extend(link_issues)

    skill_issues, skills_checked = _check_skill_parity(
        resolved_root, max_stub_bytes=max_skills_route_stub_bytes, skip_dirs=skip_dirs
    )
    issues.extend(skill_issues)

    issues.extend(
        _check_top_dir_context_coverage(resolved_root, exempt_top_dirs, skip_dirs)
    )

    size_warnings, context_files_checked = _check_context_size_warnings(
        resolved_root, warn_context_md_bytes=warn_context_md_bytes, skip_dirs=skip_dirs
    )
    issues.extend(size_warnings)

    return HygieneReport(
        root=resolved_root,
        issues=issues,
        files_scanned=files_scanned,
        links_checked=links_checked,
        context_files_checked=context_files_checked,
        skills_checked=skills_checked,
    )


def format_report(report: HygieneReport, strict: bool = False) -> str:
    """Format a concise human-readable summary and exact file:line issue lines."""
    lines = [
        f"Repo Hygiene Check (root: {report.root})",
        (
            f"Scanned: {report.files_scanned} markdown files ({report.links_checked} links), "
            f"{report.context_files_checked} CONTEXT.md files, {report.skills_checked} skills"
        ),
        (
            f"Errors: {len(report.errors)} | Warnings: {len(report.warnings)} "
            f"| Mode: {'strict' if strict else 'standard'}"
        ),
    ]
    if report.errors:
        lines.append("Error Details:")
        lines.extend(issue.format_line() for issue in report.errors)
    if report.warnings:
        lines.append("Warning Details:")
        lines.extend(issue.format_line() for issue in report.warnings)
    return "\n".join(lines)


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse CLI arguments for repository hygiene checks."""
    default_root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(
        description="Verify ICM repository hygiene invariants."
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=default_root,
        help="Repository root directory to check (default: repo root).",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Fail with exit code 1 if any soft warning is emitted.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    """Run repository hygiene checks, print the summary report, and return exit code."""
    args = _parse_args(argv)
    report = run_hygiene_checks(args.root)
    print(format_report(report, strict=args.strict))
    return report.exit_code(strict=args.strict)


if __name__ == "__main__":
    sys.exit(main())
