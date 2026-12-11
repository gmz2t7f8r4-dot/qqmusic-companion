# 给 Aru 写一个"正在听歌"的 Hook：做法与格式

> 这份文档记录**实际跑通过的写法**，包括踩过的坑。所有地址、口令都用占位符，换成自己的。
> 适用场景：每次回答前，Hook 去自己的服务端 GET 一次当前播放状态，把一行文字带进上下文。

---

## 一、它长什么样

一个 Hook 包就是一个 JSON 文件（`.aru.json`），关键结构：

```json
{
  "dataDestinations": [],
  "facets": [],
  "protocol": "aru.app.v1",
  "version": "1.0",
  "publisher": { "name": "本机作者" },
  "runtime": { "kind": "local-device" },
  "requestedPermissions": [],
  "id": "local.hook.<uuid>",
  "name": "听歌状态（正在听）",
  "localPlugin": {
    "apiVersion": 1,
    "connections": [
      { "id": "now-playing", "title": "听歌状态", "methods": ["GET"] }
    ],
    "hooks": [
      { "handler": "run", "id": "now-playing", "kind": "context.prepare" }
    ],
    "tools": [],
    "widgets": [],
    "script": "function run(input, records) { ... }"
  }
}
```

**关于 `id` 和类型**：这两种不是"你写什么就是什么"。安装时 Aru 会按包形态重写 id——
只挂 `hooks`、`widgets` 为空 → 装进去是 **Hook**（`local.hook.` 前缀）；带 `widgets` → 装进去是 **App**（`local.app.` 前缀）。

三处必须对上：

| 位置 | 值 | 说明 |
|---|---|---|
| `localPlugin.hooks[].handler` | `run` | 必须是 `script` 里的函数名 |
| `localPlugin.connections[].id` | `now-playing` | 必须和脚本里 `records.request('now-playing', ...)` 一致 |
| `localPlugin.connections[].title` | 任意 | ⚠️ 字段名是 **`title`**，不是 `name` |

---

## 二、连接（联网）怎么配

- **包里只声明** `id` / `title` / `methods`（`GET`、`POST`）。
- ⚠️ 名字字段是 **`title`**：写成 `name` 会直接装不上，报 `Invalid Aru App manifest: 未能读取数据，因为数据缺失`。
- **服务器地址和口令不写在包里**，也不进对话：安装并给协作者启用后，在该连接的设置里填：
  - 服务器地址：`https://你的域名`
  - 认证方式：`Bearer`
  - 口令：填你自己的访问口令
- 带凭据时必须是 **HTTPS**。
- 脚本里 `path` 是**相对连接基址**拼接的，开头 `/` 可有可无。
- 没配置连接时，`records.request` 会抛：
  `This connection has not been configured for this collaborator.`

---

## 三、脚本怎么写

```js
function run(input, records) {
    var DEBUG = false;   // 排查时改 true：失败原因会作为材料返回

    var data;
    try {
        data = records.request('now-playing', { method: 'GET', path: '/hook/now-playing' });
    } catch (e) {
        if (DEBUG) return { materials: [{ sourceId: 'now-playing-debug', title: '调试', text: '请求出错：' + e }] };
        return { materials: [] };
    }

    if (!data || data.ok === false) return { materials: [] };
    if (data.stale_reason) return { materials: [] };
    if (!(data.collector || {}).online) return { materials: [] };
    if (data.playback !== 'playing') return { materials: [] };

    var t = data.track || {};
    var s = Math.max(0, Math.round(Number(data.position_seconds) || 0));
    var at = Math.floor(s / 60) + ':' + (s % 60 < 10 ? '0' + (s % 60) : String(s % 60));

    return {
        materials: [{
            sourceId: 'now-playing',
            title: '听歌状态',
            text: '【正在听】' + (t.title || '未知') + ' · ' + (t.artist || '未知') + '｜放到 ' + at
        }]
    };
}
```

要点：

- 只有**确定在放**（`playback === 'playing'` 且采集器在线、数据未过期）才返回材料；其他情况一律返回 `{ materials: [] }`，一个字都不带。
- `catch` 会静默吞掉错误——**排查时一定用 `DEBUG = true` 的版本**，否则看起来像"什么都没发生"。
- 返回值里 `sourceId` 建议固定，`title` 给人看。

---

## 四、运行时的硬约束（实测/确认）

| 项 | 约束 |
|---|---|
| 触发时机 | 私聊回答前；同一轮回答里工具调用后的续轮会复用前面的材料，不重复请求 |
| 时间预算 | 单个 `context.prepare` 约 **8 秒**，多个 Hook 共用约 10 秒 |
| 超时/异常 | 只跳过这个 Hook 的材料，**不会让整轮回答失败** |
| `records` | 按"安装 + 协作者"隔离，同协作者不同对话共享；但 `context.prepare` 里**只读**，不能写缓存 |
| 请求参数 | 只接受 `method` / `path` / `query` / `body`，**不能自定义请求头** |
| 响应 | 必须是 **UTF-8 JSON**，最大 **4 MiB**，**不跟随重定向** |
| 请求头里的认证 | 只能在连接设置里配（Bearer），不能写在脚本里 |

---

## 五、踩过的坑（按顺序）

1. **`connections` 字段名**：写 `name` 会直接装不上，报 `Invalid Aru App manifest: 未能读取数据，因为数据缺失`；改成 **`title`** 才能装、请求才发得出去。
2. **脚本顶层只放函数声明**：实测在 `function run` 外面加一句 `var DEBUG = false;` 会报
   `localPlugin.script: SyntaxError: expecting ';'`。调试开关放进 `run` 内部（或打包时替换字符串）就不报。
3. **静默失败**：没配连接时 `records.request` 抛的错会被 `catch` 吞掉，表现是"装上了但什么都不注入"——排查期一定让错误变成材料。
4. **试跑验不了联网**：试跑用临时记录、连接保持离线，所以"试跑通过"只说明代码能跑、返回结构对，拿不拿得到真数据要启用后才知道。
5. **卸载重装会重置启用状态**：装完要重新给协作者勾上「回答前提供资料」。

---

## 六、怎么装（关键：Aru 只有两条路）

Aru 里没有"从文件导入"的入口，只有两种安装方式：

- 自己写：Hook 编辑页贴代码——**这条路的 Hook 没有 `connections`，调不了网络**。
- 让 AI 生成：把完整 JSON 发给自己在用的 AI，让它照原样生成 `.aru.json` 附件 → 安装。

所以流程是：

1. 把第二节的完整 JSON 原样发给 AI（**里面不含地址和口令**）
2. 它生成 `.aru.json` 附件，装上
3. **你自己**去连接设置里填地址 + Bearer + 口令（这一步别让 AI 代填，也别在对话里发口令）
4. 放歌，发一条消息验证

> 正式版和调试版建议用**不同的 `id`**，这样两个可以并存。
>
> **调试版可以长期用，不必非得换正式版**：两者只差"请求失败时会不会多一行 `请求出错：…`"。平时完全一样；真出问题时，那一行正好是"为什么没注入"的答案。如果要换正式版，装完记得**重新配一次连接**（新 id = 新安装），再把调试版移除，否则两边都会注入。

---

## 七、服务端要提供什么

一个只读端点即可：

```
GET /hook/now-playing
Authorization: Bearer <口令>
```

返回 JSON（示例）：

```json
{
  "ok": true,
  "realtime": true,
  "stale_reason": null,
  "playback": "playing",
  "track": { "title": "示例歌名", "artist": "示例歌手", "album": "示例专辑" },
  "position_seconds": 130.3,
  "position_estimated": true,
  "duration_seconds": null,
  "collector": {
    "device": "my-pc",
    "online": true,
    "last_heartbeat_at": "2026-01-01T17:41:49+08:00",
    "heartbeat_age_seconds": 2
  },
  "server_time": "2026-01-01T17:41:50+08:00",
  "note": null
}
```

- 没有采集器数据时也要返回合法 JSON，用 `ok:false` 或 `playback:"unknown_offline"` 表示，别返回 5xx（Hook 会直接跳过，但报错更难查）。
- 认证失败返回 401。
