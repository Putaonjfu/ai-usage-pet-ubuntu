<h1 align="center">AI Usage Pet · Ubuntu</h1>

<p align="center">在桌面查看 Codex 剩余额度、重置时间和 API 余额。</p>

<p align="center">
  <img src="docs/preview.png" width="360" alt="Codex Plus 用量浮条示例，显示剩余 42% 和下次重置时间">
</p>

<p align="center">
  <a href="#安装与启动">安装与启动</a> &nbsp;·&nbsp;
  <a href="#操作">日常操作</a> &nbsp;·&nbsp;
  <a href="#连接-openai-api-余额页">连接 Chrome</a> &nbsp;·&nbsp;
  <a href="#排错与测试">排错与测试</a>
</p>

## 安装与启动

需要 Ubuntu、Python 3.10+ 和已登录的 [Codex CLI](https://github.com/openai/codex)。安装脚本会在项目目录创建 Python 虚拟环境。

```bash
git clone https://github.com/Putaonjfu/ai-usage-pet-ubuntu.git
cd ai-usage-pet-ubuntu
bash install.sh
./start.sh
```

启动后可以关闭终端。下次也可以从应用菜单打开「AI 用量宠物」。

## 操作

浮条大小为 240 × 88。拖动图标可以移动窗口，双击图标或点击箭头可以展开全部额度。将鼠标悬停在重置时间上，可以查看倒计时。

| 下拉选项 | 显示内容 | 如何连接 |
| --- | --- | --- |
| Codex | ChatGPT 套餐额度或 API 组织余额 | 自动识别 Codex CLI 的登录方式 |
| DeepSeek | API 余额 | 在设置中填写 Key，或使用 `DEEPSEEK_API_KEY` 环境变量 |
| OpenAI API | 当前组织的余额 | 通过 [Chrome 扩展](chrome-extension) 连接已登录的余额页 |

在「⋯」菜单中可以刷新数据、查看下次查询时间、打开设置或退出。登录后自动启动的选项在设置里。

Codex 的额度窗口和重置时间以接口返回为准。程序不会额外添加固定的 5 小时窗口，也不会执行模型任务或使用重置卡。

### 连接 OpenAI API 余额页

1. 在浮条的「⋯」菜单中选择「连接 Chrome 余额」，复制扩展路径和连接码。
2. 在 Chrome 打开 `chrome://extensions`，启用开发者模式，选择「加载已解压的扩展程序」，载入 `chrome-extension` 目录。
3. 登录官方余额页，选好组织。在扩展中粘贴连接码并确认。

使用 ChatGPT 账号登录 Codex 时，浮条会暂停 API 网页查询。也可以在下拉列表里单独选择 OpenAI API。使用官方 API 时，扩展每分钟刷新一次已打开的余额页。关闭页面或浏览器后，查询随即暂停，扩展不会自动打开或恢复窗口。

余额对应当前组织，无法反映单个 Key 的预算。官网记录可能有延迟。登录失效后需重新登录，查询不到有效数据时浮条会清除旧余额。

<details>
<summary><strong>本地存储与扩展更新</strong></summary>

- 在设置中填写的 DeepSeek Key 保存在系统密钥环里。
- 配对信息仅保存在本机。浮条的配对文件为 `~/.config/ai-usage-pet/browser-pairing.json`，权限为 `600`。
- 余额扩展不读取或导出 Cookie、密码或 API Key。
- 更新到扩展 1.4.0 后，重新加载扩展即可，无需重新配对。

</details>

## 排错与测试

Codex 优先使用环境变量中的代理设置。如果没有设置，程序会读取 GNOME 已配置的手动 HTTP/HTTPS 代理。Wayland 下的窗口置顶行为由桌面合成器决定。

后台日志位于 `~/.cache/ai-usage-pet/app.log`。如果启动异常，可在项目目录运行前台模式查看输出。

```bash
./start.sh --foreground
```

运行 [Python 和扩展测试](tests) 需要安装项目依赖和 Node.js。

```bash
QT_QPA_PLATFORM=offscreen .venv/bin/python -m unittest discover -s tests
node tests/test_extension.js
```

运行 `bash uninstall.sh` 可移除应用菜单项和开机启动项。程序目录、设置和系统密钥环中的凭据会保留。
