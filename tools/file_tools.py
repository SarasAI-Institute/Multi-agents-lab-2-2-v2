"""
File I/O and code execution tools — carried forward from Module 1 (Lab 1.2).

The Coder agent uses these tools inside its ReACT loop.
You do not need to modify this file.

Tools
-----
write_file(path, content)   Write source code to a file on disk.
read_file(path)             Read an existing file's contents.
exec_python(code)           Run a Python snippet in a sandboxed subprocess.
dispatch_tool(name, args)   Route a tool-call name to the right handler.

TOOL_SCHEMAS                JSON schemas for the three tools — passed to the
                            OpenAI function-calling API as the `tools` argument.
"""

import json
import os
import subprocess
import tempfile
from typing import Any


def read_file(path: str) -> dict[str, Any]:
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return {"success": True, "content": fh.read(), "error": ""}
    except FileNotFoundError:
        return {"success": False, "content": "", "error": f"File not found: {path}"}
    except Exception as exc:
        return {"success": False, "content": "", "error": str(exc)}


def write_file(path: str, content: str) -> dict[str, Any]:
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(content)
        return {"success": True, "lines_written": len(content.splitlines()), "error": ""}
    except Exception as exc:
        return {"success": False, "lines_written": 0, "error": str(exc)}


def exec_python(code: str, timeout: int = 10) -> dict[str, Any]:
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=".py", delete=False, encoding="utf-8"
    ) as tmp:
        tmp.write(code)
        tmp_path = tmp.name
    try:
        result = subprocess.run(
            ["python", tmp_path],
            capture_output=True, text=True, timeout=timeout,
        )
        return {
            "success": result.returncode == 0,
            "stdout": result.stdout[:2000],
            "stderr": result.stderr[:500],
            "returncode": result.returncode,
            "error": "",
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "stdout": "", "stderr": "",
                "returncode": -1, "error": f"Timed out after {timeout}s."}
    except Exception as exc:
        return {"success": False, "stdout": "", "stderr": "",
                "returncode": -1, "error": str(exc)}
    finally:
        os.unlink(tmp_path)


def dispatch_tool(name: str, args: dict) -> dict:
    """Route a tool-call name to the correct handler function."""
    if name == "write_file":
        return write_file(args["path"], args["content"])
    if name == "read_file":
        return read_file(args["path"])
    if name == "exec_python":
        return exec_python(args["code"])
    return {"success": False, "error": f"Unknown tool: {name}"}


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "write_file",
            "description": (
                "Write Python source code to a file on disk. "
                "Creates parent directories automatically. "
                "Use this to produce every deliverable file."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string",
                             "description": "Relative file path, e.g. 'src/app.py'"},
                    "content": {"type": "string",
                                "description": "Complete file content to write."},
                },
                "required": ["path", "content"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "read_file",
            "description": "Read the contents of an existing file.",
            "parameters": {
                "type": "object",
                "properties": {
                    "path": {"type": "string",
                             "description": "Relative file path to read."},
                },
                "required": ["path"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "exec_python",
            "description": (
                "Execute a Python script and return stdout/stderr. "
                "Use this to verify that written code runs correctly "
                "before signalling completion."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "code": {"type": "string",
                             "description": "Complete Python code to execute."},
                },
                "required": ["code"],
            },
        },
    },
]
