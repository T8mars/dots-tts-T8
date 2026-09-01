# T8star-Aix dots.tts v0.6.1 安全审计

## 已落实

- 移除 ComfyUI 包中的直接 `subprocess`、动态代码执行和进程环境读取入口。
- FFmpeg 参数通过 ffmpeg-python 构造，且可执行文件只能来自整合包或系统 `PATH`。
- ComfyUI 输入、输出、音色库和模型路径采用解析后的根目录包含检查。
- `latent_stats.pt` 使用 `torch.load(weights_only=True)` 与最小 NumPy 安全全局白名单，
  并校验键、形状、有限性和正方差。
- Qwen3-ASR、ForcedAligner、SOAR、MF 与 Edit 模型继续固定 revision 和文件哈希。
- 可选 ASR 使用 Transformers 5 原生实现，不再安装旧 `qwen-asr` 依赖。
- 桌面后端启动前执行完整模型 SHA-256 校验，Python 子进程环境移除继承的
  `PYTHON*` 变量。
- 增量 ZIP 固定成员时间戳和权限元数据，并包含内置 ComfyUI 节点。
- CI 固定 GitHub Actions、ComfyUI 提交和关键依赖版本，在 Python 3.10/3.12、
  NumPy 1/2 组合上执行完整测试。

## 验证结果

- 主项目单元测试、Ruff 和 Python 编译检查通过。
- 独立节点在固定 ComfyUI V3 API 下的 schema、注册、安全和运行时测试通过。
- Transformers 5.16.1 下 MF 2-Steps CUDA 真实 ComfyUI V3 推理通过。
- 桌面 Node 运行时依赖审计为 0 已知漏洞；构建期 Electron Forge 依赖仍有上游
  未修复告警，不进入发布运行时。

## 保留边界

- v0.6.1 EXE 未配置 Authenticode 证书，Windows SmartScreen 可能警告。
- 哈希验证保证下载内容与清单一致，不替代代码签名或用户对音频授权的责任。
- ASR 原生依赖不会由节点自动安装，以避免破坏用户的 ComfyUI 核心环境。
