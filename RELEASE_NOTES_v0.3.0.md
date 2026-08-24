# T8star-Aix dots.tts v0.3.0

## 新增功能

- 桌面端新增“字幕 · 多角色 · 批量工程”工作台，可上传多个 TXT/SRT/VTT，或递归
  扫描本地文件夹。
- 新增 SRT/WebVTT 时间轴混音，导出 `master.wav`、分段 WAV、`timeline.json`、
  `timeline.srt` 和批量 ZIP。
- 支持 `[角色] 文本`、`角色：文本`、`<v 角色>文本`，桌面端支持任意数量角色，
  ComfyUI 提供 A-D 四个音色槽和默认回退音色。
- 支持 JSON 与 `原文 => 读法` 发音词典，可覆盖数字、人名、缩写与专有词。
- 每个字幕条目/文本段独立重试，并在每次尝试后原子更新 checkpoint；断点续做只
  处理失败、缺失或尚未完成的段落。
- ComfyUI 新增多角色音色映射、发音词典、字幕与多角色工程、批量任务队列四个
  V3 节点，节点总数增加到 11 个。

## 工程约定

- 字幕按原始开始时间放置音频。生成语音超出字幕槽位时不会被静默截断，
  `timeline.json` 会记录 `overflow_ms`。
- TXT 按段落处理；连续的 `角色：文本` 行会拆成独立角色段落。
- 每个工程目录由内容与推理配置指纹隔离。修改文本、音色、seed 或采样配置不会
  错误复用旧 checkpoint。
- 批量队列会隔离单个工程失败，完成的其他工程仍会进入 ZIP。

## 验收结果

- 共享核心、桌面服务、ComfyUI runtime、V3 schema 和版本一致性测试通过。
- MF 2-Steps 真实 CUDA 字幕工程：两条 SRT、48 kHz、5.5 秒时间轴、发音覆盖、
  x-vector 音色克隆和有限音频均通过。
- 同一真实工程第二次执行成功复用 2/2 个分段，未重新生成音频。
- 桌面流式工程完成两角色映射、批量 ZIP、`timeline.srt` 和 2/2 分段断点续做。

## 支持边界

- 桌面：Windows 10/11 x64 + NVIDIA CUDA。
- ComfyUI：Python 3.10-3.12、CUDA PyTorch/Torchaudio 2.8+、
  Transformers 4.57.x。
- 模型权重不随运行时发行包分发；SOAR 与 MF 2-Steps 继续使用固定 revision 和
  文件尺寸/SHA-256 校验。
