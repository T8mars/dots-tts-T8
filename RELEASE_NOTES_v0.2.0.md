# T8star-Aix dots.tts v0.2.0

## 新增功能

- 桌面端默认启用 tokenizer 感知的长文本智能分段，短文本保持单段生成。
- 新增 ComfyUI V3 `dots.tts 长文本生成` 节点，节点总数增加到七个。
- 支持 `<pause=800ms>`、`<pause=1.2s>` 显式停顿，单次停顿最长 60 秒。
- 支持中文/英文句末与软标点边界、无空格 CJK 回退切分和模型 token 上限。
- 每段从起始 seed 确定性派生独立 seed，并在结果 JSON 中记录完整计划。
- 所有分段复用同一个模型运行时和参考音频，结束后再按配置释放模型。

## 发行内容

- Windows 10/11 x64 Electron 便携桌面包，内置 CPython 3.10.20、
  PyTorch/Torchaudio 2.8.0 + CUDA 12.8。
- 固定 dots.tts v0.3.1 源码及 SOAR / MF 2-Steps 官方模型 revision。
- 独立 `comfyui-dots-tts-T8` v0.2.0 节点包、API/UI 示例工作流和模型下载脚本。
- 模型权重不随运行时分发；下载后执行文件大小与 SHA-256 校验。

## 验收结果

- MF 2-Steps 长文本节点：两段音频共 293,280 samples / 48 kHz，中间精确插入
  16,800 个零样本（350ms），无 NaN/Inf。
- SOAR 长文本节点：两段音频共 377,760 samples / 48 kHz，中间精确插入
  16,800 个零样本（350ms），无 NaN/Inf。
- 桌面流式长文本路径：两段音频共 331,680 samples / 48 kHz，显式停顿正确，
  页面启动后 HTTP 200 且长文本控件可见。
- ComfyUI V3 schema、共享规划/拼接、确定性 seed、运行时复用及版本一致性测试通过。

## 支持边界

- 桌面：Windows x64 + NVIDIA CUDA。
- ComfyUI：Python 3.10-3.12、CUDA PyTorch 和 Transformers 4.57.x。
- 本版支持 SOAR 与 MF 2-Steps。Edit、训练、STTS、SRT 和多角色批量工程仍属于
  后续版本范围。
