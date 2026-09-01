# T8star-Aix · dots.tts Windows 整合包

基于 dots.tts v0.3.1 的 Windows 10/11 x64 便携运行时与 ComfyUI V3 节点。
程序内置 CPython 3.10、PyTorch 2.8 + CUDA 12.8、桌面壳和推理 WebUI；基础使用
不需要系统 Python、Conda、Git 或 CUDA Toolkit。

## 快速开始

1. 解压发行包，运行 `T8star-Aix-dots-tts.exe`。
2. 选择 SOAR（质量优先）、MF 2-Steps（速度优先）或 dots.tts Edit（编辑已有录音）。
3. 选择已下载的完整模型目录，或点击“下载所选模型”。
4. 校验完成后点击“启动语音工作室”。首次载入模型可能需要几分钟。

模型权重不随运行时发行包分发。程序固定下载官方 revision，并对关键文件执行
SHA-256 校验；模型准备完成后可以离线推理。

## 模型与参数

- SOAR：`dots-studio/dots.tts-soar`，推荐 10-32 steps、CFG 1.2，侧重音色相似度。
- MF 2-Steps：`dots-studio/dots.tts-mf-2steps`，固定 2 steps / CFG 0，侧重速度。
- 输出为 48 kHz 音频。带参考音频与准确转写时使用 continuation clone；转写留空时
  使用 x-vector-only clone。

模型 revision、文件大小和 SHA-256 见 `resources/manifests/dots_tts_models.json`。

## 数据位置

桌面端设置、日志、输出和 Hugging Face 缓存写入 Electron 用户数据目录，不写入
程序目录或模型目录。窗口退出时后端进程会被回收。

## ComfyUI 节点

发行目录附带 `ComfyUI-Node/comfyui-dots-tts-T8`；也可使用单独的节点压缩包。
节点源码与正式版本发布于：

- GitHub：<https://github.com/T8mars/comfyui-dots-tts-T8>
- Comfy Registry：<https://registry.comfy.org/nodes/dots-tts-t8>

桌面端默认启用智能长文本分段；ComfyUI 提供独立的 `dots.tts 长文本生成`
节点。两者都使用模型 tokenizer 控制每段长度，支持中文/英文标点边界，并可在
文本中使用 `<pause=800ms>` 或 `<pause=1.2s>` 插入显式停顿。

v0.3.0 增加完整的配音工程链路：桌面端可上传或递归扫描 TXT/SRT/VTT，ComfyUI
新增多角色音色映射、发音词典、字幕工程和批量任务队列节点。字幕按原起始时间混音，
每段独立重试并写入 `checkpoint.json`；中断后再次运行只继续失败或未完成段。批量
结果会导出 master WAV、分段 WAV、`timeline.json`、`timeline.srt` 和 ZIP。

v0.4.0 增加字幕保音高时长适配、无限角色 JSON 音色库、队列暂停/继续/取消与失败项
重跑、音色库/工程模板保存导入，以及 MP3/FLAC、两遍 EBU R128 LUFS 和视频音轨
回封。Windows 包内置经过大小和 SHA-256 固定的 LGPL shared FFmpeg；许可证和
构建来源随包保留。只有单独安装 ComfyUI 节点并使用媒体导出时才需要自行提供
FFmpeg。

v0.5.0 增加本地 Qwen3-ASR 自动转写、ForcedAligner 词级时间戳和可选 CAM++ 说话人
分离。Gradio 工作室提供波形字幕时间轴，可直接编辑开始/结束时间、说话人和文本，
并导出 SRT、WebVTT、JSON 或送入批量配音工程。ASR/对齐模型固定官方 revision，
首次使用下载约 3.7 GB 权重并逐文件校验尺寸与 SHA-256。

v0.6.0 增加官方 dots.tts.edit：可替换、插入、删除或调整已有语音的情绪、音高、
语速、停顿、背景和说话人。桌面端直接使用上游 Edit Playground，ComfyUI 提供独立
Edit 模型类型与编辑节点。桌面还会启动带随机令牌的本机 ASR 隔离服务，ComfyUI
`auto` 模式可直接连接，避免把 Qwen ASR 的固定依赖安装进 ComfyUI 主环境。

v0.6.1 将可选 ASR 迁移到固定 revision 的 Transformers 5 原生模型，修复语言继承、
异常释放、断点续做预加载和模型缓存失效问题，并强化音频、路径、FFmpeg 与安全
反序列化边界。桌面后端加载模型前会执行完整 SHA-256 校验，增量更新也会同步内置
ComfyUI 节点。

启动页会显示显存分档建议，并可一键导出不包含音频、模型、工作流或令牌的诊断 ZIP。
完整桌面包可按小于 2 GiB 的分卷发布；下载全部分卷后运行随附的
`Join-T8star-Aix-dots-tts.ps1`，会逐卷及整包执行 SHA-256 校验。

桌面壳会从官方 GitHub Release 检查稳定版增量更新。补丁支持断点续传、资产大小和
SHA-256 双重核对、逐文件校验、失败回滚和更新前备份。更新只接受 Windows x64、
当前基础版本和受信任的 GitHub HTTPS 地址。开发包默认不联网检查，也不会自更新。

可在 ComfyUI Manager 中搜索 `dots-tts-t8` 安装，或将整个文件夹复制到
`ComfyUI/custom_nodes/`。模型推荐放在：

```text
ComfyUI/models/TTS/dots.tts/dots.tts-soar/
ComfyUI/models/TTS/dots.tts/dots.tts-mf-2steps/
ComfyUI/models/TTS/dots.tts/dots.tts.edit/
```

节点要求 Python 3.10-3.12、CUDA PyTorch，以及 `transformers>=5.5,<6`。节点的
依赖清单不会覆盖 ComfyUI 的 Torch、Transformers、NumPy、Pydantic 等核心依赖，
节点自身也不会调用 pip 或在导入时安装软件。

ComfyUI 的 ASR 节点是可选功能。为避免 Manager 自动替换核心 Transformers，
`transformers` 不写入节点自动依赖；需要进程内 ASR 时请先备份 ComfyUI 环境，再
手动安装 `transformers>=5.5,<6`。桌面整合包已经内置这部分运行依赖。

## Windows 兼容说明

- 桌面端支持 NVIDIA CUDA；CPU、AMD 和 Intel GPU 不作为本版实用推理目标。
- Windows 没有受支持的 pynini wheel，因此 WeTextProcessing 文本归一化默认不可用。
  可使用内置发音词典明确覆盖数字、人名和专有词；未覆盖内容仍建议预先展开。
- `torch.compile` 默认关闭，基础推理不依赖本地编译器。
- 正式版可通过 `WINDOWS_CERTIFICATE_FILE` / `WINDOWS_CERTIFICATE_PASSWORD` 或
  `WINDOWS_SIGN_WITH_PARAMS` 接入 Authenticode；没有证书时构建仍会完成，但生成的
  EXE 为未签名状态，SmartScreen 可能警告。
- 若下载网络受限，可在命令行下载脚本中传入 `--endpoint` 指定兼容镜像；revision
  与 SHA-256 校验不会因此改变。

## 责任使用

只使用已获授权和同意的参考音频。不得用于冒充、欺诈或虚假信息；请清楚标注
AI 生成语音。代码与官方已发布模型为 Apache-2.0，详情见许可证和第三方声明。
