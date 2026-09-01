# T8star-Aix dots.tts v0.6.1

## 下载与升级

新安装可下载本 Release 的完整分卷、`desktop-full-v0.6.1-parts.json` 和
`Join-T8star-Aix-dots-tts.ps1`，逐卷校验后重组完整 7z。已有 v0.6.0 用户可使用
`desktop-update-v0.6.1-from-v0.6.0.zip`；该增量包现在也会更新内置的 ComfyUI 节点。
所有发布资产摘要见 `SHA256SUMS.txt`。模型权重仍不随整合包分发。

## 主要修复

- 修复无音色提示时 `inherit` 语言导致的崩溃，并保证推理异常时也能按设置释放模型。
- 断点续做不再提前加载大模型；模型文件变化会使运行时缓存正确失效。
- 拒绝空白文本、非法采样参数、非有限/空音频和未声明的多批次音频。
- 模型调用增加进程内串行保护；`latent_stats.pt` 改为安全、白名单反序列化。
- ComfyUI 释放模型节点成为明确的工作流终点。

## ASR 与依赖安全

- 可选 ASR 迁移到 Transformers 5 原生的固定 revision 模型，移除旧
  `qwen-asr==0.0.6` 与存在已知漏洞的 Transformers 4.57.6 依赖链。
- Qwen3-ASR 和 ForcedAligner 的全部必需文件继续执行尺寸与 SHA-256 校验。
- 桌面 Python 子进程不再继承宿主的 `PYTHON*` 环境变量。

## Registry 与路径安全

- 媒体导出不再直接调用 `subprocess`，改用 ffmpeg-python 图执行。
- FFmpeg 只允许整合包内置或系统 `PATH` 中的可信可执行文件。
- 工作流输入、输出、音色库和自定义模型路径限制在 ComfyUI 管理目录内。
- Registry 版本不可覆盖，本次发布使用新版本 `0.6.1`；审核状态由 Registry 异步更新。

本版桌面 EXE 暂未签名，Windows SmartScreen 可能显示提示。
