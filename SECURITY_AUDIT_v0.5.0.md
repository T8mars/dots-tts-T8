# Build and security audit · v0.5.0

- 保持 Electron `contextIsolation=true`、`nodeIntegration=false`、sandbox、单实例和
  仅绑定 `127.0.0.1` 的后端；IPC 只接受本地 `file:` 页面或当前回环服务发送者。
- 自动更新只读取 `T8mars/comfyui-dots-tts-T8` 的稳定 GitHub Release，拒绝草稿、
  预发布、非 HTTPS 和非 GitHub 下载主机，并要求 Windows x64 与当前基础版本匹配。
- 更新清单、GitHub 资产大小/摘要、下载字节数、外层 ZIP SHA-256、内层每个文件大小
  与 SHA-256 均会核对；补丁拒绝绝对路径、反斜杠、`..`、符号链接、重复条目和
  manifest 外文件。
- 更新器只在确认应用根目录包含 `resources/app.asar` 后写入；覆盖/删除前把旧文件
  保存到 `.t8-update-backups`，任一步失败会反向恢复已更改文件。ComfyUI 节点副本和
  用户数据不进入桌面增量补丁。
- 签名配置只从构建进程环境读取 PFX 路径/密码或自定义签名参数，普通开发构建不伪造
  签名；`verify_authenticode.ps1 -RequireSigned` 会在发布前强制验证 Authenticode。
- 当前机器没有 CurrentUser 代码签名证书，也没有配置 PFX 或可信签名服务；因此只能
  验证“未签名开发构建”分支，不能声称本地成品已经签名。
- Qwen3-ASR 和 ForcedAligner 默认 revision、文件大小与 SHA-256 固定；下载完成后会
  验证全部必需文件。自定义模型路径属于用户显式选择，不会冒充固定官方模型。
- ASR 在桌面端与 TTS 运行时互斥切换并释放 CUDA 缓存，避免两个大模型常驻。说话人
  分离只读取本地 dots.tts CAM++ safetensors，不加载可执行 pickle 权重。
- 时间轴 HTML 对字幕和说话人标签做转义；时间轴写入使用受限文件名与原子替换，拒绝
  空字幕、负时间和结束不晚于开始的条目。
- ComfyUI 节点仍不调用 pip、不读取进程环境、不在导入时联网，并且不会自动安装或
  替换 Torch、Torchaudio、Torchvision、Transformers、Pydantic 或 NumPy。
- v0.4 的 FFmpeg 参数数组调用、30 分钟超时、LGPL shared 构建校验、LUFS 两遍处理、
  checkpoint 原子写入和队列安全边界继续保留。
