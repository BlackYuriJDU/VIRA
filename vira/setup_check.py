"""Guided first-run self-test used by the dashboard.

This reuses the doctor checks, then adds two things a new user actually cares
about: a real tool call and the read-only database boundary.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from vira import doctor


def _result(name: str, status: str, summary: str, *,
            detail: Optional[str] = None, fix: Optional[str] = None) -> Dict[str, Any]:
    return {
        "name": name,
        "status": status,
        "summary": summary,
        "detail": detail,
        "fix": fix,
    }


def _modules_check(kernel: Any) -> Dict[str, Any]:
    if kernel is None or getattr(kernel, "module_manager", None) is None:
        return _result("modules", "skip", "Module status was not available")
    try:
        modules = kernel.module_manager.list_modules()
        stopped = [m["name"] for m in modules if not m.get("running")]
        required = {"HealthModule", "AgentOrchestratorModule", "LoggerModule"}
        present = {m["name"] for m in modules}
        missing = sorted(required - present)
        if missing or stopped:
            detail = []
            if missing:
                detail.append("missing: " + ", ".join(missing))
            if stopped:
                detail.append("stopped: " + ", ".join(stopped))
            return _result(
                "modules", "fail", "Core modules are not running",
                detail="; ".join(detail),
                fix="Check `kernel.modules_dir` and restart VIRA from the install directory.",
            )
        return _result("modules", "ok", f"{len(modules)} core module(s) running")
    except Exception as exc:  # noqa: BLE001 - diagnostics must not crash
        return _result(
            "modules", "fail", "Could not inspect core modules",
            detail=str(exc),
            fix="Restart VIRA and check the server logs.",
        )


def _orchestration_check(kernel: Any) -> Dict[str, Any]:
    orchestrator = getattr(kernel, "agent_orchestrator", None) if kernel else None
    if orchestrator is None:
        return _result(
            "orchestration", "fail", "The agent orchestrator is not loaded",
            fix="Check `kernel.modules_dir` and restart VIRA from the install directory.",
        )
    try:
        status = asyncio.run(orchestrator.get_status())
        if not status.get("running"):
            return _result(
                "orchestration", "fail", "The agent orchestrator is stopped",
                fix="Restart VIRA and check the server logs.",
            )
        agents = len(status.get("agents") or [])
        tools = int((status.get("tools") or {}).get("total", 0))
        if not agents or not tools:
            return _result(
                "orchestration", "fail", "No agents or tools are loaded",
                detail=f"agents={agents}; tools={tools}",
                fix="Check config.yaml agents and the tool registry, then restart.",
            )
        return _result(
            "orchestration", "ok",
            f"{agents} agent(s) and {tools} tool(s) loaded",
        )
    except Exception as exc:  # noqa: BLE001 - diagnostics must not crash
        return _result(
            "orchestration", "fail", "Could not inspect the agent orchestrator",
            detail=str(exc),
            fix="Restart VIRA and check the server logs.",
        )


def _tool_check(user_id: int) -> Dict[str, Any]:
    try:
        from vira.tooling import ToolContext
        from vira.tooling.servers.vira_core.tools import ViraContextTool

        envelope = asyncio.run(ViraContextTool().invoke({}, ToolContext(user_id=user_id)))
        if envelope.ok:
            return _result("tool_runtime", "ok", "A real tool call succeeded")
        return _result(
            "tool_runtime", "fail", "A real tool call failed",
            detail=(envelope.error.message if envelope.error else "unknown error"),
            fix="Check the tool registry and agent permissions, then retry.",
        )
    except Exception as exc:  # noqa: BLE001 - diagnostics must not crash
        return _result(
            "tool_runtime", "fail", "A real tool call could not run",
            detail=str(exc),
            fix="Run `python -m vira doctor` and check the tool registry.",
        )


def _database_boundary_check(user_id: int) -> Dict[str, Any]:
    try:
        from vira.tooling.services import database_query as dbq

        rejected, reason = dbq.validate_sql("DELETE FROM devices")
        read = dbq.run_query("SELECT 1 AS ok", caller_user_id=user_id)
        if rejected:
            return _result(
                "database_boundary", "fail", "Write queries are not rejected",
                detail=reason,
                fix="Restart VIRA and run `python -m vira doctor`.",
            )
        if not read.get("ok"):
            return _result(
                "database_boundary", "fail", "A read-only query failed",
                detail=str(read.get("error") or read),
                fix="Check the database file permissions and the configured path.",
            )
        return _result(
            "database_boundary", "ok",
            "Read queries work and write queries are rejected",
        )
    except Exception as exc:  # noqa: BLE001 - diagnostics must not crash
        return _result(
            "database_boundary", "fail", "Database boundary check failed",
            detail=str(exc),
            fix="Run `python -m vira doctor` and check the database path.",
        )


def run_self_test(user_id: int, kernel: Any = None) -> Dict[str, Any]:
    config = doctor.load_config(None)
    checks: List[Dict[str, Any]] = [
        _result("server", "ok", "VIRA answered this request"),
        doctor.check_config_keys(config).as_dict(),
        doctor.check_access(config).as_dict(),
        doctor.check_notifications(config).as_dict(),
        doctor.check_tls(config, "http://localhost").as_dict(),
    ]

    from vira.llm.catalog import configured_ollama_url

    base_url = configured_ollama_url(config)
    ollama = doctor.check_ollama(base_url)
    checks.append(ollama.as_dict())
    checks.append(doctor.check_model(config, base_url, ollama.status == "ok").as_dict())
    checks.append(doctor.check_chatbot(config).as_dict())
    checks.append(doctor.check_database(config).as_dict())
    checks.append(doctor.check_master_key().as_dict())
    checks.append(_modules_check(kernel))
    checks.append(_orchestration_check(kernel))
    checks.append(_tool_check(user_id))
    checks.append(_database_boundary_check(user_id))

    counts = {"ok": 0, "warn": 0, "fail": 0, "skip": 0}
    for check in checks:
        counts[check["status"]] = counts.get(check["status"], 0) + 1
    return {
        "ok": counts["fail"] == 0,
        "status": "fail" if counts["fail"] else "warn" if counts["warn"] else "ok",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "counts": counts,
        "checks": checks,
        "next_step": (
            "Fix the failing checks above, then test again."
            if counts["fail"] else
            "Open the Chatbot and ask it about your devices."
            if counts["warn"] else
            "VIRA is ready. Open the Chatbot and ask about your devices."
        ),
    }
