# Build and security audit · v0.4.0

- 保持 Electron `contextIsolation=true`、`nodeIntegration=false`、sandbox 和仅绑定
  `127.0.0.1` 的后端；模型仓库 revision、尺寸和 SHA-256 校验未放宽。
- 队列暂停和取消只在工程/分段安全边界生效，不强杀正在写文件或正在执行的 CUDA
  kernel；每段结束后仍原子写入 checkpoint。
- “只重跑失败项”要求与原 manifest 相同的配置指纹，并保留原文件索引派生 seed；
  不会把新音色或新导出参数混入旧成功工程。
- 音色库和模板只接受 JSON 数据；本地音频路径由用户明确提供，不执行命令、脚本、
  模板表达式或自动安装。
- 媒体处理通过 `subprocess.run` 参数数组调用 FFmpeg，不经过 shell；命令有 30 分钟
  有限超时，输出位于对应工程目录。
- Windows 包使用 LGPL shared FFmpeg，不包含 GPL 编解码器；归档和每个 DLL/EXE/
  LICENSE 文件均有固定大小与 SHA-256，打包验收会再次校验。
- LUFS 使用 EBU R128 `loudnorm` 两遍测量/应用；目标限制在 -36 至 -5 LUFS。
- 视频回封复制原视频码流和字幕流，只重新编码生成音轨；`apad + shortest` 以原视频
  为持续时间边界，避免音频较短时截短画面。
- 字幕保音高变速只处理生成音频数组，不覆盖原始 `segments/*.wav`；时间轴记录所有
  适配参数。只有用户明确选择 `trim` 才裁剪超长语音。
- ComfyUI 节点依赖仍不会自动安装或替换 Torch、Torchaudio、Torchvision、
  Transformers、Pydantic 或 NumPy；单独节点也不会下载 FFmpeg。

发行包仍未做代码签名。在获得受信任的 Windows 代码签名证书前，SmartScreen
可能显示警告。
