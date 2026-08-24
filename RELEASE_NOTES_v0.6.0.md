# T8star-Aix dots.tts v0.6.0

## 下载与安装

1. 从本 Release 下载 `part001`、`part002`、`desktop-full-v0.6.0-parts.json`
   和 `Join-T8star-Aix-dots-tts.ps1`，放在同一目录。
2. 在该目录运行：
   `powershell -ExecutionPolicy Bypass -File .\Join-T8star-Aix-dots-tts.ps1 -Manifest .\desktop-full-v0.6.0-parts.json`
3. 脚本会逐卷校验并重组 `T8star-Aix-dots-tts-v0.6.0-win32-x64.7z`；解压后运行
   `T8star-Aix-dots-tts.exe`。模型权重不随整合包分发，可在启动器内下载并校验。

已有 v0.5.0 用户可使用 `desktop-update-v0.6.0-from-v0.5.0.zip`；所有资产摘要见
`SHA256SUMS.txt`。本版暂未签名，Windows SmartScreen 可能显示提示。

## 语音编辑

- 桌面启动器新增官方 `dots.tts.edit` 模型入口，直接复用上游 Edit Playground。
- 支持语音替换、插入、删除、情绪、音高、语速、停顿、增强、背景音和说话人迁移。
- ComfyUI 新增独立 Edit 模型加载器和语音编辑节点，输出标准 48 kHz `AUDIO`、
  目标转写和结构化编辑报告。
- Edit 模型固定到官方 revision，并对所有必需文件执行尺寸与 SHA-256 校验。

## ASR 隔离与诊断

- 桌面端自动启动带随机令牌的 loopback ASR sidecar；ComfyUI `auto` 模式优先使用
  sidecar，避免把 `qwen-asr` 和固定 Transformers 安装进用户主环境。
- sidecar 只接受本机 HTTP、拒绝重定向与任意模型路径，限制音频大小，并使用短期发现文件。
- ASR 默认转写后释放显存；兼容保留 `in_process_legacy` 模式。
- 环境报告新增显存总量/空闲量、计算能力、BF16、cuDNN 和显存配置建议。
- 桌面端与 ComfyUI 都可导出隐私约束诊断 ZIP，不收集环境变量、令牌、音频、
  工作流、输出或模型权重。

## 分发与供应链

- 完整桌面归档支持拆成小于 2 GiB 的校验分卷，可作为 GitHub Release 资产发布。
- 提供 PowerShell 合并器；每卷以及合并后的归档都执行 SHA-256 和大小校验。
- 便携目录新增 `BUILDINFO.json` 与 `FILEMANIFEST.json`，记录上游、集成和节点提交及
  逐文件哈希。
- 根仓库移除上游 PyPI 发布工作流，避免 T8 Release 误发布官方包。
- CI 固定 ComfyUI 提交运行真实 V3 schema 测试，不再把缺少 `comfy_api` 的跳过当成通过。

## 兼容说明

- NVIDIA CUDA 仍是桌面实用推理目标；显存建议为经验分档，不是硬性保证。
- 没有桌面 sidecar 时，ComfyUI 可继续使用 `in_process_legacy`，但需用户自行准备
  `qwen-asr==0.0.6` 与 `transformers==4.57.6`。
- 本版未加入 Authenticode 签名；相关构建入口保留，等待后续证书。
