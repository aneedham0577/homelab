import subprocess
import sys
import tempfile

from fastmcp import FastMCP

mcp = FastMCP("sandbox")


@mcp.tool()
def run_python(code: str, timeout_seconds: int = 10) -> dict:
    """Execute short Python code in an isolated subprocess with a timeout and truncated output."""
    timeout = min(max(timeout_seconds, 1), 30)
    with tempfile.TemporaryDirectory() as tmpdir:
        try:
            proc = subprocess.run(
                [sys.executable, "-I", "-c", code],
                cwd=tmpdir,
                capture_output=True,
                text=True,
                timeout=timeout,
                env={"PATH": "/usr/local/bin:/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"},
            )
            return {
                "returncode": proc.returncode,
                "stdout": proc.stdout[:4000],
                "stderr": proc.stderr[:4000],
            }
        except subprocess.TimeoutExpired:
            return {"error": f"Execution timed out after {timeout}s."}
