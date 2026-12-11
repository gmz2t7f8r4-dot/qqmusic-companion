"""把 hook 的 JS 拼成 Aru 能导入的 .aru.json 包。

改完 now-playing.js 跑一次这个脚本，重新生成包，别手改 JSON。

用法：
    python build_package.py
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = (HERE / "now-playing.js").read_text(encoding="utf-8")

package = {
    "protocol": "aru.app.v1",
    "id": "local.app.qqmusic-now-playing",
    "name": "听歌状态（正在听）",
    "version": "1.0",
    "publisher": {"name": "本机作者"},
    "runtime": {"kind": "local-device"},
    "requestedPermissions": [],
    "dataDestinations": [],
    "facets": [],
    "localPlugin": {
        "apiVersion": 1,
        # 连接 ID 必须和脚本里 records.request('now-playing', ...) 一致
        "connections": [
            {
                "id": "now-playing",
                "name": "听歌状态",
                "methods": ["GET"],
            }
        ],
        "hooks": [
            {"id": "prepare", "kind": "context.prepare", "handler": "run"}
        ],
        "tools": [],
        "widgets": [],
        "script": SCRIPT,
    },
}

out = HERE / "now-playing.aru.json"
out.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
print("已生成", out, len(json.dumps(package, ensure_ascii=False)), "字符")
