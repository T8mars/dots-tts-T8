# T8star-Aix dots.tts v0.5.0

## 新增功能

- 桌面 Gradio 工作室新增 Qwen3-ASR 自动转写与 Qwen ForcedAligner 时间戳，可选择
  语言或自动识别，并输出 SRT、标准时间轴 JSON 和结构化报告。
- 新增可选 CAM++ 说话人分离。它只从用户已有 dots.tts 模型读取
  `speaker_encoder.safetensors`，按字幕片段生成说话人标签，不为此加载完整 TTS。
- 新增波形字幕时间轴编辑器：可导入 SRT、WebVTT、JSON，修改开始/结束时间、
  说话人和文本，实时刷新可视预览，再导出或送入批量配音工程。
- ComfyUI 增加 `T8_DotsTTS_Transcribe` 和 `T8_DotsTTS_Timeline` 两个 V3 输出节点，
  保留 v0.4 的 11 个节点 ID；两个新节点都能直接作为队列终点预览字幕。
- Windows 桌面壳新增稳定版自动更新：支持断点续传、GitHub 资产核对、SHA-256、
  逐文件校验、版本约束、更新前备份、失败回滚与自动重启。
- 新增环境变量驱动的 Authenticode 签名和签名验收脚本；仓库不保存证书或密码。

## 模型与依赖

- 桌面包内置 `qwen-asr==0.0.6` 和 `transformers==4.57.6` 运行依赖。
- 默认 ASR 为 `Qwen/Qwen3-ASR-0.6B`，ForcedAligner 为
  `Qwen/Qwen3-ForcedAligner-0.6B`；两者使用固定 revision 和逐文件 SHA-256 清单。
- ASR/对齐权重约 3.7 GB，不随运行时归档分发，首次使用时下载到用户 HF 缓存。
- ComfyUI 节点不会自动安装 Qwen ASR，也不会自动升级 Torch、Transformers、
  NumPy 或 Pydantic。需要 ASR 节点时由用户手动安装固定版本并评估其他节点兼容性。

## 验收重点

- Qwen3-ASR、ForcedAligner 和单说话人 CAM++ 分离已在 NVIDIA CUDA 上真实运行；
  输出包含非空文本、合法毫秒时间戳、SRT 和标准时间轴 JSON。
- Gradio 6.17.3 完整 UI 构建、时间轴往返、服务层文件导出和 ASR 引擎缓存通过。
- ComfyUI 13 个 V3 schema、示例工作流、独立打包边界和原有 TTS 推理链路保持兼容。
- 自动更新构建/应用、恶意 ZIP 路径、资产摘要、下载完整性和回滚备份测试通过。

## 代码签名状态

签名流水线已经就绪，但当前构建机没有可用的 Windows 代码签名证书。因此本次本地
验证包为未签名包；取得受信任证书后，用环境变量注入并执行
`npm run verify:signature -- -RequireSigned` 才可作为已签名发行物发布。
