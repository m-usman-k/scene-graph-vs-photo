import base64
import io
import json
import shutil
import subprocess
import tempfile

from PIL import Image


def ask(model, text, pictures=(), effort="medium", timeout=240):
    """One question with labelled pictures through the Claude Code command line, all tools off."""
    content = []
    for label, file in pictures:
        jpeg = io.BytesIO()
        Image.open(file).convert("RGB").save(jpeg, "JPEG", quality=92)
        if label:
            content.append({"type": "text", "text": label})
        content.append({"type": "image", "source": {
            "type": "base64", "media_type": "image/jpeg",
            "data": base64.b64encode(jpeg.getvalue()).decode()}})
    content.append({"type": "text", "text": text})
    message = json.dumps({"type": "user", "message": {"role": "user", "content": content}})
    command = [shutil.which("claude") or "claude", "-p", "--model", model, "--effort", effort,
               "--tools", "", "--setting-sources", "", "--strict-mcp-config",
               "--no-session-persistence",
               "--system-prompt", "Answer the question from what you are given.",
               "--input-format", "stream-json", "--output-format", "stream-json", "--verbose"]
    done = subprocess.run(command, input=message + "\n", capture_output=True, text=True,
                          encoding="utf-8", cwd=tempfile.gettempdir(), timeout=timeout)
    for line in reversed(done.stdout.splitlines()):
        if line.startswith("{") and (data := json.loads(line)).get("type") == "result":
            return data["result"] or ""
    raise RuntimeError((done.stderr or done.stdout)[-400:])
