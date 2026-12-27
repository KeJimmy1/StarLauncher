# StarLauncher

面向 Windows 的我的世界启动器； Minecraft: Java Edition 启动器，采用自然清新的浅色界面，并提供中英双语标签。

A Windows Minecraft: Java Edition launcher with a light, nature-inspired interface and bilingual Chinese/English labels.

## Windows 发行版 / Windows release

从 [`release/StarLauncher-v1.6-Windows-x64.zip`](release/StarLauncher-v1.6-Windows-x64.zip) 下载发行包。解压整个 ZIP 后双击 `StarLauncher.exe`。它包含运行所需的 Python 和应用组件，目标电脑不用单独安装 Python、PySide6 或启动器依赖。

Download [`release/StarLauncher-v1.6-Windows-x64.zip`](release/StarLauncher-v1.6-Windows-x64.zip), extract the complete archive, and double-click `StarLauncher.exe`. Python and the app libraries are bundled, so they do not need to be installed separately.

启动器需要与 Minecraft 版本兼容的 Java。当前版本规则为：Minecraft 1.17 使用 Java 16；1.18–1.20.4 使用 Java 17；1.20.5–1.21.x 使用 Java 21；26.x 使用 Java 25。下载游戏文件和 Microsoft 登录需要联网。

Install a Java version compatible with the Minecraft release: Java 16 for 1.17, Java 17 for 1.18–1.20.4, Java 21 for 1.20.5–1.21.x, and Java 25 for 26.x. Internet access is required to download game files and sign in with Microsoft.

发行 ZIP 的 SHA-256 值在 [`release/SHA256SUMS.txt`](release/SHA256SUMS.txt) 中。

The release ZIP's SHA-256 digest is recorded in [`release/SHA256SUMS.txt`](release/SHA256SUMS.txt).

## 功能 / Features

- 浏览 Minecraft 官方版本并安装、修复原版版本。 / Browse official Minecraft versions and install or repair vanilla versions.
- 后台安装并显示进度。 / Install versions in the background with progress reporting.
- 使用本地离线档案或 Microsoft 授权档案启动游戏。 / Launch with local offline profiles or Microsoft-authenticated profiles.
- 自定义游戏目录、管理已安装版本并查看启动日志。 / Set the game directory, manage installed versions, and inspect launch logs.
- 星星软件图标、导航图标和随程序打包的中文字体。 / Star app icon, navigation artwork, and bundled Chinese font.

## 从源码运行 / Run from source

需要 64 位 Python 3.12。于仓库根目录运行：

Requires 64-bit Python 3.12. From the repository root:

```powershell
py -3.12 -m pip install -r requirements.txt
py -3.12 main.py
```

在 Windows 上构建单文件 EXE：

Build the one-file EXE on Windows:

```powershell
py -3.12 -m pip install pyinstaller
py -3.12 -m PyInstaller --clean --noconfirm StarLauncher.spec
```

构建产物会写入 `dist/StarLauncher.exe`。`build/` 和 `dist/` 是本机生成目录，已由 `.gitignore` 忽略。

The build output is `dist/StarLauncher.exe`. Local `build/` and `dist/` output is ignored by Git.

## 账户与数据 / Accounts and data

Microsoft 登录通过浏览器授权流程完成。每位使用者需在启动器中填写自己的 Microsoft Entra 应用 Client ID；仓库和发行包不包含账号密码、刷新令牌或 Client ID。刷新令牌由 Windows 凭据管理器保存，不写入 `accounts.json`。

Microsoft sign-in uses browser authorization. Each user supplies their own Microsoft Entra app Client ID in the launcher. This repository and release archive contain no account passwords, refresh tokens, or Client ID. Refresh tokens are stored in the Windows credential vault rather than `accounts.json`.

配置和账户档案位于 `%APPDATA%\StarLauncher\`，默认游戏目录为 `%APPDATA%\StarLauncher\game`，启动日志位于 `%APPDATA%\StarLauncher\logs\latest-launch.log`。

Settings and profiles are stored in `%APPDATA%\StarLauncher\`, the default game directory is `%APPDATA%\StarLauncher\game`, and the launch log is `%APPDATA%\StarLauncher\logs\latest-launch.log`.

## 许可 / License

本项目源码使用根目录 `LICENSE` 中的 MIT 许可。打包的 Noto Sans SC 字体使用 `fonts/OFL.txt` 中的 SIL Open Font License。第三方依赖仍受各自上游许可约束。

The project source uses the MIT License in `LICENSE`. The bundled Noto Sans SC font is covered by the SIL Open Font License in `fonts/OFL.txt`. Third-party dependencies remain subject to their respective upstream licenses.
