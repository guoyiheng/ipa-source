# ipa-source

个人使用的 AltStore / LiveContainer IPA 源。

正式地址：

```text
https://ipa.yiheng.run/apps.json
```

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

也可以使用深链接：

```text
livecontainer://source?url=https%3A%2F%2Fipa.yiheng.run%2Fapps.json
```

LiveContainer 不会在后台自动更新 App。刷新源后点 `Install`，再选择相同 Bundle ID 的旧 App 进行替换。

## 注意

- Swipt 使用 nightly 构建，版本号可能长期保持 `0.1.0`，但构建号和日期会变化。
- EeveeSpotifyReincarnated 使用非 PATCHED 的 IPA 条目，不使用 `.deb`。
- 本仓库只保存源 JSON，不重新分发 IPA 安装包。
