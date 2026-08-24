# Build and security audit · v0.3.0

- Electron renderer 保持 `contextIsolation=true`、`nodeIntegration=false` 和 sandbox；
  后端仅绑定 `127.0.0.1` 动态端口。
- 模型仓库/revision 固定，关键权重文件继续执行尺寸与 SHA-256 校验；节点导入不
  下载模型、不初始化 CUDA、不调用 pip。
- 批量扫描只接受用户明确提供的文件/目录，并只发现 `.txt`、`.srt`、`.vtt`；
  归档内路径来自经过清理的工程名和工程目录相对路径。
- 工程目录由文本、seed、采样配置、音色资产元数据/内容指纹生成，避免不兼容配置
  复用旧缓存。
- checkpoint 使用同目录临时文件和原子替换；Windows 上仅对短暂
  `PermissionError` 做六次有限退避，不会无限等待。
- 断点续做前会重新打开并校验成功段 WAV；空音频、采样率冲突、NaN/Inf 会被拒绝。
- 时间轴重叠采用 float32 混音，峰值超过 1 时统一归一化并在 JSON 中记录增益。
- 发音词典和角色映射仅处理本地用户输入，不执行脚本、命令或模板表达式；正则模式
  仅适用于用户自己提供的高级规则。
- 节点依赖清单仍不会安装或替换 Torch、Torchaudio、Torchvision、Transformers、
  Pydantic 或 NumPy。
- MF 2-Steps 真实 CUDA 字幕工程与 checkpoint 恢复均产生有限的 48 kHz 音频。

发行包未做代码签名。在获得受信任的 Windows 代码签名证书前，SmartScreen 仍可能
显示警告。
