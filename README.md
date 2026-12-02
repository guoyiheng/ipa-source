# ipa-source

个人使用的 AltStore / LiveContainer IPA 源。

主地址（R2 直链下载）：

```text
https://ipa.yiheng.run/apps.json
```

兼容备用源（Let’s Encrypt 证书链，回源 GitHub）：

```text
https://ipa-source.pages.dev/apps-pages.json
```

主源的 IPA 文件会镜像到 Cloudflare R2，通过 `dl.yiheng.run` 下载；只有最新版本会镜像。备用源中的下载地址全部走 `pages.dev`，用于 R2 或自定义域不可用时排查。

当前包含：

- NeoFreeBird (X)
- PiliPlus
- Swipt（nightly 构建）
- EeveeSpotifyReincarnated（非 PATCHED）

## 项目结构

```text
.
├── apps.json                        # 源文件，Cloudflare Pages 直接提供
├── index.html                       # 可选的网页入口
├── _headers                         # Cloudflare Pages 响应头
├── functions/
│   ├── p.js                         # 同域下载代理（兼容旧地址）
│   └── p.ipa.js                     # 以 .ipa 结尾的下载代理入口
├── scripts/
│   ├── update_source.py             # 抓取并生成 apps.json
│   └── publish.ps1                  # Windows 一键更新
└── .github/workflows/
    └── update-source.yml            # 每天自动检查更新
```

## Cloudflare Pages

在 Cloudflare Dashboard 中使用 GitHub 集成创建 Pages 项目：

- Git 仓库：`guoyiheng/ipa-source`
- 生产分支：`main`
- Framework preset：`None`
- Build command：留空
- Build output directory：`/`
- Root directory：`/`

部署完成后添加自定义域名：

```text
ipa.yiheng.run
```

之后每次推送到 `main`，Cloudflare Pages 会自动重新部署。

## 自动更新

`.github/workflows/update-source.yml` 每天 03:17 UTC 运行一次，也可以手动触发：

1. 打开 GitHub 仓库的 `Actions` 页面。
2. 选择 `Update AltStore source`。
3. 点 `Run workflow`。

工作流会重新生成 `apps.json`；只有版本发生变化时才提交，提交后 Cloudflare Pages 自动部署。

## 下载代理

主源的下载地址会写成 R2 公共地址，例如：

```text
https://dl.yiheng.run/apps/<bundle-id>/<version>/<filename>.ipa
```

自动更新任务会从 GitHub Releases 下载最新 IPA，上传到 R2 的 `ipa-source` 存储桶，再把源里的最新版本地址改写为 R2 地址。若对象已存在且大小一致，会直接跳过重复上传。

兼容备用源的下载地址仍会写成：

```text
https://ipa-source.pages.dev/p.ipa?u=<原始下载地址>
```

这个 Pages Function 会从 GitHub Releases 或 catbox 拉取文件，再通过 Cloudflare 转给手机。支持 `Range` 请求和断点续传。

代理只允许 GitHub 和 catbox 的地址，不是开放代理。

## 本地更新

在项目根目录运行：

```powershell
.\scripts\publish.ps1
```

如果 GitHub API 限流，可以传入令牌：

```powershell
.\scripts\publish.ps1 -GitHubToken "你的_token"
```

## 添加到 LiveContainer

在 `Sources` 页面点 `+`，输入：

```text
https://ipa.yiheng.run/apps.json
```

主源提示 TLS 错误时改用：

```text
https://ipa-source.pages.dev/apps-pages.json
```

也可以使用深链接：

```text
livecontainer://source?url=https%3A%2F%2Fipa.yiheng.run%2Fapps.json
```

备用源深链接：

```text
livecontainer://source?url=https%3A%2F%2Fipa-source.pages.dev%2Fapps-pages.json
```

LiveContainer 不会在后台自动更新 App。刷新源后点 `Install`，再选择相同 Bundle ID 的旧 App 进行替换。

## 注意

- Swipt 使用 nightly 构建，版本号可能长期保持 `0.1.0`，但构建号和日期会变化。
- EeveeSpotifyReincarnated 使用非 PATCHED 的 IPA 条目；`.deb` 是越狱插件包，LiveContainer 不能直接安装，请用源里的 IPA。
- 本仓库只保存源 JSON，不重新分发 IPA 安装包。
- 主源使用 Cloudflare 自定义域名的 Google Trust Services 证书；部分旧客户端可能不信任。备用源使用 `pages.dev` 的 Let’s Encrypt 证书，专门用于兼容这类客户端。
