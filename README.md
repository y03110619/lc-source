# 我的 LC 源（LiveContainer / AltStore 风格源）

一个 LiveContainer 应用源，结构已搭好。之后你报一个软件，就按格式往 `apps.json` 里加一条；部署到网上后，手机端 LiveContainer 刷新即可看到。

当前已收录（5 个，IPA 均留在作者 Release 上，本源不转存安装包，仅经公益代理中转）：

| 应用 | 版本 | 开发者 | 用途 |
| --- | --- | --- | --- |
| GestaltEdit | 3.0.2 | frs0n | iOS 27 MobileGestalt 编辑器（Siri AI / 灵动岛 / 台前小窗） |
| WQFiles | 0.9.90 | kolbicz | 文件浏览 · 数据管理 · 缓存清理（iOS 15–27） |
| iPadn | 2.3.5 | mengangs | App Store 下载 · 历史版本降级 · TestFlight 下载 |
| WQManager | 0.7.2 | hseons | 应用数据备份 · 恢复 · 缓存清理（iOS 26–27） |
| Camlo | 1.3.5 | Kianuni | 动态锁屏壁纸工坊 |

> 源格式为标准 AltSource / AltStore JSON，LiveContainer、SideStore、AltStore 均可识别。

- **仓库**：https://github.com/y03110619/lc-source
- **源地址（填进 LiveContainer）**：`https://y03110619.github.io/lc-source/apps.json`
- **网页预览**：`https://y03110619.github.io/lc-source/`

---

## 一、目录结构

```
lc-source/
├── apps.json            # ★ 主源文件：手机端添加的就是这个地址
├── app.example.json     # 单条软件模板（格式参考，未加入主源）
├── index.html           # 网页预览页（浏览器打开可看源里有哪些应用）
├── README.md
├── scripts/
│   └── sync_source.py   # 自动同步最新 release 的脚本
├── .github/workflows/
│   └── sync-source.yml   # 每日定时同步工作流
└── assets/
    ├── ipa/             # 可选：把本地 IPA 放这里，用相对路径引用
    └── icons/          # 可选：把图标放这里，用相对路径引用
```

---

## 二、镜像加速（国内下载用）

GitHub Release 附件、`raw.githubusercontent.com` 图片在国内常慢或失败，源里的下载链接统一套一层公益加速前缀。

**主前缀（2026-12 实测可用）**：

```
https://gh-proxy.com/
```

拼法：把原始 GitHub 链接完整跟在前缀后面，不改链接本身。

```
原始：https://github.com/作者/仓库/releases/download/版本/xxx.ipa
加速：https://gh-proxy.com/https://github.com/作者/仓库/releases/download/版本/xxx.ipa

原始：https://raw.githubusercontent.com/作者/仓库/分支/图标.png
加速：https://gh-proxy.com/https://raw.githubusercontent.com/作者/仓库/分支/图标.png
```

**备选前缀（主前缀抽风时换一个，拼法相同）**：

| 前缀 | 备注 |
| --- | --- |
| `https://gh-proxy.org/` | 同系备用 |
| `https://fastgit.cc/` | Release 下载 |
| `https://tvv.tw/` | 备用 |

> 说明：
> - 公益代理只加速公开资源，不要携带 Token / Cookie，也不要批量循环下载，避免限流。
> - `ghfast.top`、`ghproxy.net`、`mirror.ghproxy.com` 等旧入口当前已失效，不要再用。
> - 源文件 `apps.json` 本身走 GitHub Pages（`github.io`），不套前缀；图标/截图若来自 raw 才需要套前缀。

---

## 三、本地预览（可选）

`index.html` 需要通过 HTTP 打开（直接双击 file:// 会因浏览器限制读不到 `apps.json`）。

```bash
cd lc-source
python3 -m http.server 8080
# 浏览器访问 http://localhost:8080
```

---

## 四、在 LiveContainer 里添加源

1. 打开 LiveContainer → 底部 **「源 / Sources」** 选项卡。
2. 点 **`+`**，粘贴源地址 `https://y03110619.github.io/lc-source/apps.json`，确认添加。
3. 展开源，找到应用点 **安装**。

深度链接（手机浏览器打开即可跳转添加）：

```
livecontainer://source?url=https%3A%2F%2Fy03110619.github.io%2Flc-source%2Fapps.json
```

---

## 五、一条软件要填哪些字段

添加新软件时，会填好 `apps.json` 里的这条记录。字段含义：

| 字段 | 必填 | 说明 |
| --- | --- | --- |
| `name` | 是 | 应用显示名 |
| `bundleIdentifier` | 是 | 应用包名（如 `me.ssus.gestaltedit1`），同一源内不可重复 |
| `developerName` | 是 | 开发者名 |
| `version` | 是 | 版本号，如 `2.3.1` |
| `versionDate` | 是 | 发布时间，ISO 8601，如 `2026-11-16T16:03:54Z` |
| `downloadURL` | 是 | **IPA 直链**，已套 `gh-proxy.com` 加速前缀；必须 HTTPS、可直接下载 |
| `size` | 是 | IPA 大小，**单位字节**（不是 KB/MB） |
| `localizedDescription` | 是 | 应用详细介绍 |
| `iconURL` | 否 | 图标图片直链（PNG/JPG），来自 raw 时同样套加速前缀；留空则显示占位 |
| `subtitle` | 否 | 一句话简介，显示在名称下方 |
| `versionDescription` | 否 | 本版更新说明 |
| `tintColor` | 否 | 主题色，十六进制，如 `6D5EF5` |
| `screenshotURLs` | 否 | 截图图片直链数组，可为空 |
| `beta` | 否 | 是否标记为测试版 |

### IPA 下载地址怎么选

- **优先用作者 Release 的直链**（GitHub Releases / 官方下载页），再套加速前缀，最稳、无需自己存包。
- 如果 IPA 放在本仓库 `assets/ipa/` 里，地址写成相对路径：`assets/ipa/xxx.ipa`（走 Pages，无需代理）。
- 图标放 `assets/icons/` 同理。

---

## 六、后续怎么加软件

直接把软件信息发我即可，最好包含：

- 软件名 / GitHub 仓库地址（有仓库我自己去查版本、IPA 链接、大小、图标）；
- 已有 IPA 或图标也可以一并发我。

流程：核对最新版本 → 取 IPA 直链并套加速前缀 → 取字节大小 → 补全条目写进 `apps.json` → 推送仓库。
GitHub Pages 一般自动更新，手机端刷新源即可看到。

### 自动同步（GitHub Actions）

仓库内自带工作流 `.github/workflows/sync-source.yml`，每天北京时间 06:30 自动跑一次 `scripts/sync_source.py`：

- 查每个收录应用对应仓库的 latest release，按规则匹配 IPA 资产，下载解包核对主包名；
- 回写 `apps.json` 的版本号、发布日期、字节大小与下载直链（仍套 `gh-proxy.com` 前缀，**不转存安装包**）；
- 检测到更新就自动提交回 `main`，Pages 随后重建；无更新则不产生提交。

自动跳过并在 Actions 日志告警的情况：latest 为预发布/草稿、资产匹配不唯一、**主包名发生变化**、下载核对失败。这些情况需人工确认后再收录。也可在仓库 **Actions** 页面手动触发一次。

> 新增收录的应用，需在 `scripts/sync_source.py` 顶部的 `SYNC` 映射里补上 `owner / repo / 资产匹配规则`，否则该条只保留现有版本、不参与自动同步。

---

## 七、注意事项

- 源内应用超过 **50 个**后，LiveContainer 里需要用搜索按钮查找。
- `apps.json` 必须是合法 JSON：逗号、引号不能漏；改完可用任意 JSON 校验器检查。
- 收录的若是 `unsigned.ipa`，安装时仍需在 LiveContainer / 签名工具内完成签名与运行；源只负责分发安装包。
- 修改系统配置类工具（如修改 MobileGestalt 的应用）存在风险，建议先备份，不要在主力机上随意尝试。
