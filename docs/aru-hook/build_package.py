"""把 hook 的 JS 拼成 Aru 能导入的 .aru.json。

关键点（实测）：
- Aru 按 id 前缀区分类型，hook 包必须是 `local.hook.<uuid>`；写成 `local.app.*` 会被当 App 清单校验，报"数据缺失"。
- 包里不要塞 `connections`（真实能装的 hook 包里没有这个字段）。

改完 now-playing.js 跑一次，会生成两个包：
    now-playing.aru.json        正常版（出错时安静）
    now-playing.debug.aru.json  调试版（出错时把原因带进上下文）

用法：
    python build_package.py
"""

from __future__ import annotations

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = (HERE / "now-playing.js").read_text(encoding="utf-8")

BASE = {
    "dataDestinations": [],
    "facets": [],
    "protocol": "aru.app.v1",
    "version": "1.0",
    "publisher": {"name": "本机作者"},
    "runtime": {"kind": "local-device"},
    "requestedPermissions": [],
}


def build(debug: bool) -> dict:
    script = SCRIPT.replace("var DEBUG = false;", "var DEBUG = %s;" % ("true" if debug else "false"))
    package = dict(BASE)
    package.update(
        {
            "id": "local.hook.a1b2c3d4-1111-4222-8333-944455556666" if not debug
            else "local.hook.a1b2c3d4-7777-4888-8999-aaaaaabbbbbb",
            "name": "听歌状态（正在听）" + ("·调试版" if debug else ""),
            "localPlugin": {
                "apiVersion": 1,
                # 字段是 id / title / methods（title 不是 name）；服务器地址和口令安装后在连接设置里填
                "connections": [
                    {"id": "now-playing", "title": "听歌状态", "methods": ["GET"]}
                ],
                "hooks": [{"handler": "run", "id": "now-playing", "kind": "context.prepare"}],
                "tools": [],
                "widgets": [],
                "script": script,
            },
        }
    )
    return package


for debug, filename in ((False, "now-playing.aru.json"), (True, "now-playing.debug.aru.json")):
    out = HERE / filename
    out.write_text(json.dumps(build(debug), ensure_ascii=False, indent=2), encoding="utf-8")
    print("已生成", out)
