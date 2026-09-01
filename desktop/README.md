# T8star-Aix · dots.tts Desktop

Windows 便携桌面整合包。桌面壳负责模型选择/下载、文件校验、进程生命周期、日志和用户数据，
推理界面复用固定版本的 dots.tts Gradio 应用。

## 开发启动

先在项目根目录运行 `tools/prepare_windows_runtime.ps1`，准备独立的 `.runtime-venv` 运行环境，然后：

```powershell
cd desktop
npm install
npm start
```

## 便携打包

项目根目录需要存在 `.python/<runtime>/python.exe` 与完整 `.runtime-venv/Lib/site-packages`：

```powershell
tools\prepare_ffmpeg_runtime.ps1
cd desktop
npm run package
npm run verify:runtime
npm run verify:signature
```

模型权重不会复制进桌面包。首次启动可以选择完整模型目录，或下载固定 revision 的 SOAR / MF-2steps。

v0.2.0 默认启用 tokenizer 感知的长文本分段。文本中可使用 `<pause=800ms>`
或 `<pause=1.2s>` 插入显式停顿，设置面板可调整每段 token 上限和自动段间停顿。

v0.3.0 新增“字幕 · 多角色 · 批量工程”工作台：可上传多个 TXT/SRT/VTT，也可逐行
填写本地文件或文件夹路径。SRT/VTT 会保留时间轴；TXT 按段落或带角色的行处理。
每段独立重试并写入 checkpoint，重新运行时可跳过已经成功的段落。

v0.4.0 新增字幕保音高时长适配、队列暂停/继续/取消和失败项重跑、音色库/工程模板
导入导出、MP3/FLAC、两遍 LUFS 标准化和视频音轨回封。FFmpeg 准备脚本只接受
`manifests/ffmpeg_windows.json` 中固定大小和 SHA-256 的 LGPL shared 构建。

角色可使用 `[旁白] 文本`、`旁白：文本` 或 `<v 旁白>文本` 标注。角色音色映射
支持内置 preset 或自定义参考音频：

```json
{
  "旁白": "female",
  "小明": {"preset": "child"},
  "角色C": {
    "audio": "D:/voices/c.wav",
    "transcript": "参考音频逐字转写",
    "language": "ZH"
  }
}
```

发音词典可逐行填写 `2026 => 二零二六`、`张三 => 章三`，也可使用 JSON 规则。
批量完成后可下载 ZIP；其中包含 master WAV、每段 WAV、`timeline.json`、
`timeline.srt` 和 `checkpoint.json`。

v0.5.0 新增 Qwen3-ASR + ForcedAligner 自动字幕、CAM++ 说话人分离和可编辑波形字幕
时间轴。桌面运行时使用 Transformers 5 原生 Qwen3-ASR；模型权重仍在首次使用时按固定 revision
下载并校验，不进入发行归档。

v0.6.0 新增官方 dots.tts Edit 工作室、独立 ASR sidecar、显存分档建议、一键诊断包、
完整包校验分卷以及 `BUILDINFO.json` / `FILEMANIFEST.json` 构建溯源。

v0.6.1 将 ASR 更新为 Transformers 5 原生实现，移除旧依赖链；同时增加模型启动前
完整 SHA-256 校验、隔离的 Python 子进程环境，以及会同步 ComfyUI 节点的确定性增量包。

桌面壳会读取同一 GitHub 仓库的稳定 Release，下载 `desktop-update.json` 与对应
增量 ZIP。更新包支持续传、SHA-256、逐文件校验、失败回滚和本地备份。发布时可设置
下列环境变量启用 Authenticode：

```powershell
$env:WINDOWS_CERTIFICATE_FILE = "D:\certs\publisher.pfx"
$env:WINDOWS_CERTIFICATE_PASSWORD = "<从安全存储注入>"
npm run package
npm run verify:signature -- -RequireSigned
```

也可通过 `WINDOWS_SIGN_WITH_PARAMS` 使用证书存储或硬件签名参数。证书、密码和
thumbprint 不应写入仓库。没有证书时开发/验证包保持未签名。
