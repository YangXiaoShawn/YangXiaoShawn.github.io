#!/usr/bin/env python3
"""Write assets/data/progress.json: an aggregate progress snapshot of private repositories.

The public site shows how private research is progressing without exposing it. This script
reads scripts/progress_sources.json, queries GitHub through the already-authenticated GitHub
CLI with read-only GET requests, computes aggregate counts and writes a deterministic,
bilingual JSON file for the site generator.

The output carries only aggregate metrics, stage status, milestones and dates. Before
writing, the script asserts that no private repository name, organisation name, URL, file
path or token-like string appears in it. Tokens are never read, printed or stored.

Run locally (it needs private-repository access, so it is not part of CI):

    PYTHONUTF8=1 python scripts/build_progress_snapshot.py
    PYTHONUTF8=1 python scripts/build_progress_snapshot.py --as-of 2026-12-12 --config PATH
"""

from __future__ import annotations

import argparse
import ast
import csv
import io
import json
import re
import subprocess
import sys
from datetime import date, datetime, time, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "scripts" / "progress_sources.json"
SECTIONS = ("research_bank", "trove_quant", "finance_os")
MILESTONE_STATUSES = {"done", "active", "planned"}
STREAM_STATUSES = {"active", "maintained", "paused"}
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
PATH_LIKE_RE = re.compile(
    r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+"
    r"|\b[\w-]+\.(?:py|jsonl?|md|csv|parquet|html?|ipynb|toml|ya?ml|txt|tsv|lean)\b"
)
# Ratios such as 40/30/30 and contract codes such as IF/T or T/TF are not paths.
NON_PATH_SLASH_RE = re.compile(r"\d+(?:/\d+)+|[A-Z]{1,3}(?:/[A-Z]{1,3})+")


def looks_like_path(value: str) -> bool:
    return any(NON_PATH_SLASH_RE.fullmatch(match.group(0)) is None for match in PATH_LIKE_RE.finditer(value))


TOKEN_LIKE_RE = re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}|github_pat_\w{20,}|hf_[A-Za-z0-9]{20,}")


class SnapshotError(RuntimeError):
    """Raised for any condition that must stop the build."""


# --------------------------------------------------------------------------- GitHub access


def run_gh(args: list[str]) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(["gh", *args], capture_output=True, check=False)
    except FileNotFoundError as exc:
        raise SnapshotError("GitHub CLI `gh` was not found on PATH") from exc


def require_gh_auth() -> None:
    """Fail loudly unless gh is logged in to github.com and the API answers."""
    if run_gh(["auth", "status", "--active", "--hostname", "github.com"]).returncode != 0:
        raise SnapshotError("gh is not authenticated for github.com; run `gh auth login` first")
    proc = run_gh(["api", "--method", "GET", "user", "--jq", ".login"])
    if proc.returncode != 0 or not proc.stdout.strip():
        raise SnapshotError("gh is logged in but the GitHub API rejected the request (`gh api user`)")


def gh_api(endpoint: str, *, raw: bool = False, paginate: bool = False,
           jq: str | None = None, allow_404: bool = False) -> str | None:
    """GET one GitHub API endpoint. Never sends a body, so it cannot write."""
    args = ["api", "--method", "GET", endpoint]
    if raw:
        args += ["-H", "Accept: application/vnd.github.raw"]
    if paginate:
        args.append("--paginate")
    if jq:
        args += ["--jq", jq]
    proc = run_gh(args)
    if proc.returncode != 0:
        message = proc.stderr.decode("utf-8", "replace").strip()
        if allow_404 and "HTTP 404" in message:
            return None
        raise SnapshotError(f"GET {endpoint} failed: {message[:300]}")
    return proc.stdout.decode("utf-8")


@lru_cache(maxsize=None)
def repo_meta(repo: str) -> dict:
    return json.loads(gh_api(f"repos/{repo}"))


def pushed_date(repo: str) -> str:
    return repo_meta(repo)["pushed_at"][:10]


@lru_cache(maxsize=None)
def repo_file(repo: str, path: str) -> str:
    text = gh_api(f"repos/{repo}/contents/{quote(path)}", raw=True)
    return text.lstrip("﻿")


@lru_cache(maxsize=None)
def repo_json(repo: str, path: str) -> Any:
    return json.loads(repo_file(repo, path))


@lru_cache(maxsize=None)
def repo_csv(repo: str, path: str) -> tuple[dict, ...]:
    return tuple(csv.DictReader(io.StringIO(repo_file(repo, path))))


@lru_cache(maxsize=None)
def tree_entries(repo: str, directory: str) -> tuple[dict, ...]:
    ref = f"HEAD:{directory}" if directory else "HEAD"
    data = json.loads(gh_api(f"repos/{repo}/git/trees/{quote(ref, safe=':/')}"))
    if data.get("truncated"):
        raise SnapshotError(f"tree listing truncated for a configured directory in {repo}")
    return tuple(data["tree"])


@lru_cache(maxsize=None)
def commit_count(repo: str, since: str, until: str) -> int:
    out = gh_api(f"repos/{repo}/commits?since={since}&until={until}&per_page=100",
                 paginate=True, jq=".[].sha")
    return sum(1 for line in out.splitlines() if line.strip())


# --------------------------------------------------------------------------- value operations


class Context:
    def __init__(self, config: dict, as_of: date):
        self.config = config
        self.as_of = as_of
        self.window_days = int(config["activity_window_days"])
        start = datetime.combine(as_of - timedelta(days=self.window_days), time.min, timezone.utc)
        end = datetime.combine(as_of, time.max.replace(microsecond=0), timezone.utc)
        self.since = start.strftime("%Y-%m-%dT%H:%M:%SZ")
        self.until = end.strftime("%Y-%m-%dT%H:%M:%SZ")
        rule = config["status_rule"]
        self.active_days = int(rule["active_max_days"])
        self.maintained_days = int(rule["maintained_max_days"])

    def days_since(self, iso_date: str) -> int:
        return (self.as_of - date.fromisoformat(iso_date)).days

    def status_for(self, iso_date: str) -> str:
        age = self.days_since(iso_date)
        if age <= self.active_days:
            return "active"
        if age <= self.maintained_days:
            return "maintained"
        return "paused"


def json_pointer(obj: Any, pointer: list) -> Any:
    for key in pointer:
        try:
            obj = obj[key]
        except (KeyError, IndexError, TypeError) as exc:
            raise SnapshotError(f"JSON pointer {pointer!r} not found") from exc
    return obj


def to_int(value: Any, what: str) -> int:
    if isinstance(value, bool) or not isinstance(value, (int, str)):
        raise SnapshotError(f"{what}: expected a count, got {type(value).__name__}")
    try:
        return int(str(value).replace(",", ""))
    except ValueError as exc:
        raise SnapshotError(f"{what}: {value!r} is not a count") from exc


def range_size(value: Any) -> int:
    match = re.fullmatch(r"\s*(\d+)\s*[-–]\s*(\d+)\s*", str(value))
    if not match:
        raise SnapshotError(f"range_size: {value!r} is not a 'start-end' range")
    start, end = int(match.group(1)), int(match.group(2))
    if end < start:
        raise SnapshotError(f"range_size: {value!r} is reversed")
    return end - start + 1


@lru_cache(maxsize=None)
def round_status(repo: str, path: str, params_json: str) -> dict:
    """Round-one counts, mirroring the bank's own progress index rules."""
    params = json.loads(params_json)
    rows = [json.loads(line) for line in repo_file(repo, path).splitlines() if line.strip()]
    done = set(params["done_statuses"])
    prefix = params["excluded_blocked_prefix"]
    active = [r for r in rows
              if not str(r.get("blocked")).startswith(prefix) and not r.get(params["replaced_field"])]

    def layer_done(row: dict, layer: str) -> bool:
        return (row.get(layer) or {}).get("status") in done

    def dossier_complete(row: dict) -> bool:
        quality = row.get(params["quality_field"]) or {}
        return (all(layer_done(row, layer) for layer in params["layers"])
                and all(quality.get(key) in done for key in params["quality_keys"]))

    legacy = sum(1 for r in active if r.get(params["legacy_field"]))
    out = {
        "rows": len(rows),
        "active": len(active),
        "legacy": legacy,
        "new": len(active) - legacy,
        "dossier_complete": sum(1 for r in active if dossier_complete(r)),
    }
    for layer in params["layers"]:
        out[f"layer_done:{layer}"] = sum(1 for r in active if layer_done(r, layer))
    return out


@lru_cache(maxsize=None)
def py_registry(repo: str, path: str, params_json: str) -> dict:
    """Count sections and modules in a Python registry by parsing it (never executing it)."""
    params = json.loads(params_json)
    tree = ast.parse(repo_file(repo, path))
    sections_node = None
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(
                isinstance(t, ast.Name) and t.id == params["sections_variable"] for t in node.targets):
            sections_node = node.value
    if not isinstance(sections_node, ast.List):
        raise SnapshotError("py_registry: sections list not found")
    sections = []
    for element in sections_node.elts:
        if not isinstance(element, ast.Dict):
            raise SnapshotError("py_registry: unexpected section entry")
        fields = {k.value: v for k, v in zip(element.keys, element.values) if isinstance(k, ast.Constant)}
        section_id = fields.get("id")
        modules = fields.get("modules")
        if not isinstance(section_id, ast.Constant) or not isinstance(modules, ast.List):
            raise SnapshotError("py_registry: section without id or module list")
        statuses = []
        for call in modules.elts:
            if not (isinstance(call, ast.Call) and getattr(call.func, "id", None) == params["module_helper"]):
                raise SnapshotError("py_registry: unexpected module entry")
            status = params["default_status"]
            index = params["status_arg_index"]
            if len(call.args) > index:
                status = ast.literal_eval(call.args[index])
            for keyword in call.keywords:
                if keyword.arg == "status":
                    status = ast.literal_eval(keyword.value)
            statuses.append(status)
        sections.append({
            "id": section_id.value,
            "ready": statuses.count(params["ready_status"]),
            "planned": statuses.count(params["planned_status"]),
            "total": len(statuses),
        })
    if not sections:
        raise SnapshotError("py_registry: no sections found")
    return {
        "sections": sections,
        "section_count": len(sections),
        "modules_total": sum(s["total"] for s in sections),
        "modules_ready": sum(s["ready"] for s in sections),
        "modules_planned": sum(s["planned"] for s in sections),
    }


def evaluate(name: str, spec: dict, default_repo: str | None, owner: dict, ctx: Context) -> int | str:
    """Compute one named value from its op spec."""
    op = spec["op"]
    repo = spec.get("repo", default_repo)
    if not repo:
        raise SnapshotError(f"value {name!r}: no repository configured")
    path = spec.get("path")
    if op == "json_get":
        result: Any = json_pointer(repo_json(repo, path), spec["pointer"])
    elif op == "json_len":
        container = json_pointer(repo_json(repo, path), spec.get("pointer", []))
        if not isinstance(container, (list, dict)):
            raise SnapshotError(f"value {name!r}: json_len target is not a list or object")
        result = len(container)
    elif op == "json_count":
        items = json_pointer(repo_json(repo, path), spec.get("pointer", []))
        if not isinstance(items, list):
            raise SnapshotError(f"value {name!r}: json_count target is not a list")
        where = spec["where"]
        result = sum(1 for item in items
                     if isinstance(item, dict) and all(item.get(k) == v for k, v in where.items()))
    elif op in ("csv_len", "csv_count"):
        rows = repo_csv(repo, path)
        if not rows:
            raise SnapshotError(f"value {name!r}: CSV has no rows")
        if op == "csv_len":
            result = len(rows)
        else:
            column = spec["column"]
            if column not in rows[0]:
                raise SnapshotError(f"value {name!r}: CSV column missing")
            allowed = set(spec["in"])
            result = sum(1 for row in rows if row[column] in allowed)
    elif op == "regex":
        flags = re.MULTILINE if spec.get("multiline") else 0
        match = re.search(spec["pattern"], repo_file(repo, path), flags)
        if not match:
            raise SnapshotError(f"value {name!r}: pattern not found; the source text has changed")
        captured = match.group(1)
        if spec.get("split"):
            result = len([part for part in captured.split(spec["split"]) if part.strip()])
        elif spec.get("type") == "str":
            result = captured.strip()
        else:
            result = to_int(captured, name)
    elif op == "tree_count":
        pattern = re.compile(spec.get("pattern", ""))
        result = sum(1 for entry in tree_entries(repo, spec.get("dir", ""))
                     if entry["type"] == spec["type"] and pattern.search(entry["path"]))
    elif op == "commits":
        result = commit_count(repo, ctx.since, ctx.until)
    elif op == "pushed":
        result = pushed_date(repo)
    elif op == "round_status":
        params = json.dumps(owner["round_status"], sort_keys=True)
        result = json_pointer(round_status(repo, path, params), [spec["key"]])
    elif op == "py_registry":
        params = json.dumps(owner["py_registry"], sort_keys=True)
        result = json_pointer(py_registry(repo, path, params), [spec["key"]])
    else:
        raise SnapshotError(f"value {name!r}: unknown op {op!r}")
    if spec.get("transform") == "range_size":
        result = range_size(result)
    elif spec.get("transform"):
        raise SnapshotError(f"value {name!r}: unknown transform")
    if isinstance(result, str) and spec.get("type") == "str":
        return result
    if isinstance(result, str) and DATE_RE.match(result):
        return result
    return to_int(result, name)


def evaluate_all(specs: dict, default_repo: str | None, owner: dict, ctx: Context) -> dict:
    return {name: evaluate(name, spec, default_repo, owner, ctx)
            for name, spec in specs.items() if not name.startswith("_")}


# --------------------------------------------------------------------------- rendering


def formatted(values: dict, ctx: Context) -> dict:
    out = {"window_days": f"{ctx.window_days}"}
    for key, value in values.items():
        out[key] = f"{value:,}" if isinstance(value, int) else str(value)
    return out


def render_text(template: Any, fmt: dict, what: str) -> str:
    if not isinstance(template, str) or not template.strip():
        raise SnapshotError(f"{what}: missing text")
    try:
        return template.format_map(fmt)
    except KeyError as exc:
        raise SnapshotError(f"{what}: unknown placeholder {exc}") from exc


def bilingual(obj: Any, fmt: dict, what: str) -> dict:
    if not isinstance(obj, dict):
        raise SnapshotError(f"{what}: expected {{'en', 'zh'}}")
    return {lang: render_text(obj.get(lang), fmt, f"{what}.{lang}") for lang in ("en", "zh")}


def render_metrics(specs: list, fmt: dict, what: str) -> list:
    metrics = []
    for i, spec in enumerate(specs):
        metric = {
            "value": render_text(spec["value"], fmt, f"{what}[{i}].value"),
            "label": bilingual(spec["label"], fmt, f"{what}[{i}].label"),
        }
        if "detail" in spec:
            metric["detail"] = bilingual(spec["detail"], fmt, f"{what}[{i}].detail")
        metrics.append(metric)
    return metrics


def render_progress(specs: list, values: dict, fmt: dict, what: str) -> list:
    progress = []
    for i, spec in enumerate(specs):
        done, total = values[spec["done"]], values[spec["total"]]
        if not (isinstance(done, int) and isinstance(total, int) and 0 <= done <= total and total > 0):
            raise SnapshotError(f"{what}[{i}]: invalid done/total {done!r}/{total!r}")
        progress.append({
            "label": bilingual(spec["label"], fmt, f"{what}[{i}].label"),
            "done": done,
            "total": total,
            "unit": bilingual(spec["unit"], fmt, f"{what}[{i}].unit"),
        })
    return progress


def render_milestones(specs: list, values: dict, fmt: dict, what: str) -> list:
    milestones = []
    for i, spec in enumerate(specs):
        when = spec.get("date") or values.get(spec.get("date_value", ""))
        if not isinstance(when, str) or not DATE_RE.match(when):
            raise SnapshotError(f"{what}[{i}]: invalid date")
        if spec["status"] not in MILESTONE_STATUSES:
            raise SnapshotError(f"{what}[{i}]: invalid status")
        milestones.append({
            "date": when,
            "status": spec["status"],
            "label": bilingual(spec["label"], fmt, f"{what}[{i}].label"),
        })
    return milestones


def base_section(cfg: dict, values: dict, ctx: Context, name: str) -> dict:
    fmt = formatted(values, ctx)
    return {
        "summary": bilingual(cfg["summary"], fmt, f"{name}.summary"),
        "metrics": render_metrics(cfg["metrics"], fmt, f"{name}.metrics"),
        "progress": render_progress(cfg.get("progress", []), values, fmt, f"{name}.progress"),
        "milestones": render_milestones(cfg.get("milestones", []), values, fmt, f"{name}.milestones"),
    }


# --------------------------------------------------------------------------- sections


def build_research_bank(cfg: dict, ctx: Context) -> dict:
    values = evaluate_all(cfg["values"], cfg["repo"], cfg, ctx)
    section = base_section(cfg, values, ctx, "research_bank")
    streams, dates = [], [pushed_date(cfg["repo"])]
    for stream in cfg["streams"]:
        what = f"research_bank.streams[{stream['id']}]"
        stream_values = evaluate_all(stream.get("values", {}), stream["repo"], cfg, ctx)
        fmt = formatted(stream_values, ctx)
        updated = pushed_date(stream["repo"])
        dates.append(updated)
        streams.append({
            "id": stream["id"],
            "label": bilingual(stream["label"], fmt, f"{what}.label"),
            "summary": bilingual(stream["summary"], fmt, f"{what}.summary"),
            "status": ctx.status_for(updated),
            "updated": updated,
            "metrics": render_metrics(stream.get("metrics", []), fmt, f"{what}.metrics"),
        })
    section["streams"] = streams
    section["updated"] = max(dates)
    return section


def keyword_family(text: str, name: str, families: dict, order: list, use_patterns: bool) -> str | None:
    for family_id in order:
        family = families[family_id]
        if any(keyword.lower() in text for keyword in family.get("keywords", [])):
            return family_id
        if use_patterns and any(re.search(p, name) for p in family.get("name_patterns", [])):
            return family_id
    return None


def build_trove_quant(cfg: dict, ctx: Context, private_names: set) -> dict:
    org, limit = cfg["org"], int(cfg["list_limit"])
    proc = run_gh(["repo", "list", org, "--limit", str(limit),
                   "--json", "name,description,pushedAt,isArchived,isEmpty"])
    if proc.returncode != 0:
        raise SnapshotError(f"gh repo list failed: {proc.stderr.decode('utf-8', 'replace')[:300]}")
    repos = json.loads(proc.stdout.decode("utf-8"))
    if len(repos) >= limit:
        raise SnapshotError("repository list may be truncated; raise list_limit")
    if cfg.get("exclude_empty"):
        repos = [r for r in repos if not r["isEmpty"]]
    if not repos:
        raise SnapshotError("organisation returned no repositories")
    repos.sort(key=lambda r: r["name"].lower())
    for repo in repos:
        private_names.add(repo["name"])
        private_names.add(f"{org}/{repo['name']}")

    # Strategy catalogs (aggregate counts only; strategy names are never read into the output).
    catalog = cfg["catalog"]
    required = [catalog[k] for k in ("source_column", "asset_class_column", "capability_column",
                                     "verification_column")] + list(catalog["text_columns"])
    catalog_rows, collections = [], 0
    for repo in repos:
        if repo["isArchived"]:
            continue
        text = gh_api(f"repos/{org}/{repo['name']}/contents/{quote(catalog['file'])}",
                      raw=True, allow_404=True)
        if text is None:
            continue
        rows = list(csv.DictReader(io.StringIO(text.lstrip("﻿"))))
        if not rows or any(column not in rows[0] for column in required):
            raise SnapshotError("a strategy catalog is empty or lacks the configured columns")
        collections += 1
        catalog_rows.extend((repo["name"], row) for row in rows)
    if not catalog_rows:
        raise SnapshotError("no strategy catalog found in the organisation")
    rows_by_source: dict[str, list] = {}
    migrated_to: dict[str, str] = {}
    source_re = re.compile(r"([^/\s]+)/([^/\s]+?)/?$")
    for collection, row in catalog_rows:
        match = source_re.search(row[catalog["source_column"]].strip())
        if match and match.group(1).lower() == org.lower():
            rows_by_source.setdefault(match.group(2).lower(), []).append(row)
            migrated_to.setdefault(match.group(2).lower(), collection)

    # Classification.
    classification = cfg["classification"]
    families = {f["id"]: f for f in cfg["families"]}
    order = classification["order"]
    fallback = classification["fallback"]
    for family_id in [*order, fallback, *classification["catalog_asset_classes"].values()]:
        if family_id not in families:
            raise SnapshotError(f"classification refers to unknown family {family_id!r}")
    members: dict[str, list] = {f["id"]: [] for f in cfg["families"]}
    for repo in repos:
        name = repo["name"].lower()
        family_id = keyword_family(f"{name} {(repo['description'] or '').lower()}", name,
                                   families, order, use_patterns=True)
        if family_id is None:
            # Not classifiable from its own metadata: use its row in a strategy catalog, if any.
            for row in rows_by_source.get(name, []):
                text = " ".join(row[c] for c in catalog["text_columns"]).lower()
                asset_class = row[catalog["asset_class_column"]].strip()
                family_id = (keyword_family(text, name, families, order, use_patterns=False)
                             or classification["catalog_asset_classes"].get(asset_class))
                if family_id:
                    break
        members[family_id or fallback].append(repo)

    pushed = {r["name"]: r["pushedAt"][:10] for r in repos}
    in_window = {r["name"] for r in repos
                 if not r["isArchived"] and ctx.days_since(pushed[r["name"]]) <= ctx.window_days}

    def effective_push(repo: dict) -> str | None:
        """A live repository counts by its own push; an archived one only through the
        collection that now holds its strategy (if any)."""
        if not repo["isArchived"]:
            return pushed[repo["name"]]
        collection = migrated_to.get(repo["name"].lower())
        return pushed.get(collection) if collection else None

    streams = []
    for family in cfg["families"]:
        group = members[family["id"]]
        if not group:
            continue
        live = [d for d in (effective_push(r) for r in group) if d]
        updated = max(live) if live else max(pushed[r["name"]] for r in group)
        family_values = {
            "repos": len(group),
            "archived": sum(1 for r in group if r["isArchived"]),
            "active": sum(1 for r in group if r["name"] in in_window),
        }
        fmt = formatted(family_values, ctx)
        what = f"trove_quant.streams[{family['id']}]"
        streams.append({
            "id": family["id"],
            "label": bilingual(family["label"], fmt, f"{what}.label"),
            "summary": bilingual(family["summary"], fmt, f"{what}.summary"),
            "status": ctx.status_for(updated) if live else "paused",
            "updated": updated,
            "metrics": render_metrics(cfg["family_metrics"], fmt, f"{what}.metrics"),
        })

    full_values = set(catalog["full_backtest_values"])
    values = {
        "repos_total": len(repos),
        "repos_archived": sum(1 for r in repos if r["isArchived"]),
        "families": len(streams),
        "active_30d": len(in_window),
        "latest_update": max(pushed.values()),
        "strategy_projects": len(catalog_rows),
        "collections": collections,
        "full_backtest": sum(1 for _, row in catalog_rows
                             if row[catalog["capability_column"]].strip() in full_values),
        "ci_verified": sum(1 for _, row in catalog_rows
                           if catalog["verified_marker"] in row[catalog["verification_column"]]),
    }
    section = base_section(cfg, values, ctx, "trove_quant")
    section["streams"] = streams
    section["updated"] = values["latest_update"]
    return section


def platform_config(config: dict, hashes: set[str]) -> dict:
    """The finance section of a local snapshot config.

    Prefer the public id. A local file may still use an older key: accept it
    only when the whole key normalizes to a digest in the hash list. The key
    is never printed.
    """
    block = config.get("finance_os")
    if isinstance(block, dict):
        return block
    from forbidden_names import digest, normalize_name
    found = None
    for key, value in config.items():
        if not isinstance(key, str) or not isinstance(value, dict):
            continue
        if digest(normalize_name(key)) not in hashes:
            continue
        if found is not None:
            raise SnapshotError("finance_os config is ambiguous")
        found = value
    if found is None:
        raise SnapshotError("finance_os config is missing")
    return found


def build_finance_os(cfg: dict, ctx: Context) -> dict:
    values = evaluate_all(cfg["values"], cfg["repo"], cfg, ctx)
    section = base_section(cfg, values, ctx, "finance_os")
    fmt = formatted(values, ctx)
    updated = pushed_date(cfg["repo"])
    registry = py_registry(cfg["repo"], cfg["values"]["sections"]["path"],
                           json.dumps(cfg["py_registry"], sort_keys=True))
    streams = []
    for entry in registry["sections"]:
        text = cfg["sections"].get(entry["id"])
        if text is None:
            raise SnapshotError(f"no curated text for platform section {entry['id']!r}")
        section_fmt = formatted({"ready": entry["ready"], "planned": entry["planned"]}, ctx)
        what = f"finance_os.streams[{entry['id']}]"
        streams.append({
            "id": entry["id"],
            "label": bilingual(text["label"], section_fmt, f"{what}.label"),
            "summary": bilingual(text["summary"], section_fmt, f"{what}.summary"),
            "status": ctx.status_for(updated),
            "updated": updated,
            "metrics": render_metrics(cfg["section_metrics"], section_fmt, f"{what}.metrics"),
        })
    section["streams"] = streams
    section["updated"] = updated
    section["version"] = values["version"]
    section["capabilities"] = [
        {"label": bilingual(c["label"], fmt, f"finance_os.capabilities[{i}].label"),
         "summary": bilingual(c["summary"], fmt, f"finance_os.capabilities[{i}].summary")}
        for i, c in enumerate(cfg["capabilities"])
    ]
    section["disclaimer"] = bilingual(cfg["disclaimer"], fmt, "finance_os.disclaimer")
    return section


# --------------------------------------------------------------------------- checks


def configured_private_names(node: Any, found: set) -> set:
    """Collect every repository named anywhere in the config (plus its bare name)."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key in ("repo", "repos"):
                for repo in [value] if isinstance(value, str) else value:
                    found.add(repo)
                    found.add(repo.split("/", 1)[-1])
            else:
                configured_private_names(value, found)
    elif isinstance(node, list):
        for item in node:
            configured_private_names(item, found)
    return found


def string_values(node: Any):
    if isinstance(node, dict):
        for value in node.values():
            yield from string_values(value)
    elif isinstance(node, list):
        for item in node:
            yield from string_values(item)
    elif isinstance(node, str):
        yield node


def normalize(text: str) -> str:
    return re.sub(r"[^0-9a-z一-鿿]", "", text.lower())


def assert_no_leaks(text: str, snapshot: dict, private_names: set, forbidden: list, min_len: int) -> None:
    lowered = text.lower()
    for term in sorted(private_names | set(forbidden)):
        if term.lower() in lowered:
            raise SnapshotError("a private repository or organisation name would be published")
    if "github.com/" in lowered or "://" in lowered:
        raise SnapshotError("a URL would be published")
    values = list(string_values(snapshot))
    normalized_values = [normalize(v) for v in values]
    for term in sorted(private_names | set(forbidden)):
        key = normalize(term)
        if len(key) >= min_len and re.search(r"[a-z]", key) and any(key in v for v in normalized_values):
            raise SnapshotError("a private name would be published in a reformatted spelling")
    for value in values:
        if looks_like_path(value):
            raise SnapshotError(f"a path-like string would be published: {value[:60]!r}")
        if TOKEN_LIKE_RE.search(value):
            raise SnapshotError("a token-like string would be published")


def check_bilingual(obj: Any, what: str) -> None:
    if not (isinstance(obj, dict) and set(obj) == {"en", "zh"}
            and all(isinstance(v, str) and v.strip() for v in obj.values())):
        raise SnapshotError(f"{what}: not a complete bilingual object")


def section_keys(name: str) -> set[str]:
    """Keys a homepage section must have, and no others."""
    required = {"updated", "summary", "metrics", "progress", "milestones", "streams"}
    if name == "finance_os":
        required |= {"version", "capabilities", "disclaimer"}
    return required


def validate_section(name: str, section: dict) -> None:
    """Validate one homepage progress section. Shared with the public importer."""
    if set(section) != section_keys(name):
        raise SnapshotError(f"{name}: keys {sorted(section)} do not match the schema")
    if not DATE_RE.match(section["updated"]):
        raise SnapshotError(f"{name}.updated is not a date")
    check_bilingual(section["summary"], f"{name}.summary")
    metric_lists = [section["metrics"]] + [s["metrics"] for s in section["streams"]]
    for metrics in metric_lists:
        for metric in metrics:
            if not isinstance(metric["value"], str):
                raise SnapshotError(f"{name}: metric values must be strings")
            check_bilingual(metric["label"], f"{name}.metric.label")
            if "detail" in metric:
                check_bilingual(metric["detail"], f"{name}.metric.detail")
    for stream in section["streams"]:
        if stream["status"] not in STREAM_STATUSES or not DATE_RE.match(stream["updated"]):
            raise SnapshotError(f"{name}.streams[{stream['id']}]: bad status or date")
        check_bilingual(stream["label"], f"{name}.stream.label")
        check_bilingual(stream["summary"], f"{name}.stream.summary")
    ids = [s["id"] for s in section["streams"]]
    if len(ids) != len(set(ids)):
        raise SnapshotError(f"{name}: duplicate stream ids")


def validate_schema(snapshot: dict) -> None:
    if not DATE_RE.match(snapshot["generated_at"]):
        raise SnapshotError("generated_at is not a date")
    for name in SECTIONS:
        validate_section(name, snapshot[name])


# --------------------------------------------------------------------------- main


def _name_hashes() -> set[str]:
    from forbidden_names import load_hashes
    path = ROOT / "config" / "forbidden_name_hashes.txt"
    if not path.is_file():
        return set()
    return load_hashes(path)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG,
                        help="configuration file (default: scripts/progress_sources.json)")
    parser.add_argument("--output", type=Path, default=None,
                        help="output file (default: the config's 'output', relative to the repository root)")
    parser.add_argument("--as-of", type=date.fromisoformat, default=None,
                        help="snapshot date YYYY-MM-DD (default: today, UTC)")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    config = json.loads(args.config.read_text(encoding="utf-8"))
    as_of = args.as_of or datetime.now(timezone.utc).date()
    output = args.output or ROOT / config["output"]
    ctx = Context(config, as_of)

    require_gh_auth()
    private_names = configured_private_names(config, set())
    snapshot = {
        "generated_at": as_of.isoformat(),
        "research_bank": build_research_bank(config["research_bank"], ctx),
        "trove_quant": build_trove_quant(config["trove_quant"], ctx, private_names),
        "finance_os": build_finance_os(platform_config(config, _name_hashes()), ctx),
    }
    text = json.dumps(snapshot, sort_keys=True, indent=2, ensure_ascii=False) + "\n"
    validate_schema(snapshot)
    privacy = config["privacy"]
    assert_no_leaks(text, snapshot, private_names, privacy["forbidden_terms"],
                    int(privacy["normalized_min_length"]))

    output.parent.mkdir(parents=True, exist_ok=True)
    data = text.encode("utf-8")
    output.write_bytes(data)
    try:
        shown = output.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        shown = output.name
    streams = sum(len(snapshot[name]["streams"]) for name in SECTIONS)
    print(f"wrote {shown}: {len(data):,} bytes, as of {as_of.isoformat()}, "
          f"{len(SECTIONS)} sections, {streams} streams; privacy checks passed")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SnapshotError as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
