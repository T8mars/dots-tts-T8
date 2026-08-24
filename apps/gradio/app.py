from __future__ import annotations

import argparse
import importlib.util
import json
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING

REPO_ROOT = Path(__file__).resolve().parents[2]
SRC_ROOT = REPO_ROOT / "src"

for import_root in (REPO_ROOT, SRC_ROOT):
    import_root_str = str(import_root)
    if import_root_str not in sys.path:
        sys.path.insert(0, import_root_str)

from apps.gradio.constants import (  # noqa: E402
    DEFAULT_EXECUTION_MODE,
    DEFAULT_GUIDANCE_SCALE,
    DEFAULT_HOST,
    DEFAULT_INPUT_TEXT,
    DEFAULT_LOG_FILE,
    DEFAULT_MAX_GENERATE_LENGTH,
    DEFAULT_NUM_STEPS,
    DEFAULT_OUTPUT_DIR,
    DEFAULT_OUTPUT_RETENTION,
    DEFAULT_PORT,
    DEFAULT_PRECISION,
    DEFAULT_PROMPT_NAME,
    DEFAULT_SEED,
    DEFAULT_SPEAKER_SCALE,
)

if TYPE_CHECKING:
    import gradio as gr

DEBUG_GRADIO_ENABLED = os.environ.get("DEBUG_GRADIO", "0") == "1"
TEXT_NORMALIZATION_AVAILABLE = importlib.util.find_spec("tn") is not None


PLAYGROUND_CSS = """
.gradio-container {
    width: min(1600px, calc(100vw - 32px)) !important;
    max-width: none !important;
    margin: 0 auto !important;
    padding-left: 0 !important;
    padding-right: 0 !important;
}

.gradio-container,
.gradio-container .gradio-container {
    --block-label-background-fill: #CCE5FF;
    --block-label-text-color: #6666FF;
    --block-label-border-color: #99c7ee;
    --block-label-text-weight: 600;
    --block-title-background-fill: #CCE5FF;
    --block-title-text-color: #6666FF;
    --block-title-border-color: #99c7ee;
    --block-title-border-width: var(--block-label-border-width);
    --block-title-radius: var(--block-label-radius);
    --block-title-padding: var(--block-label-padding);
    --block-title-text-size: var(--block-label-text-size);
    --block-title-text-weight: 600;
}

.gradio-container label[data-testid="block-label"],
.gradio-container label[data-testid="block-label"] *,
.gradio-container span[data-testid="block-info"],
.gradio-container span[data-testid="block-info"] * {
    background: #CCE5FF !important;
    border-color: #99c7ee !important;
    color: #6666FF !important;
    fill: #6666FF !important;
    font-family: Verdana, Geneva, "PingFang SC", "Hiragino Sans GB", "Microsoft YaHei", "Noto Sans CJK SC", sans-serif !important;
    font-style: normal !important;
    font-size: 0.78rem !important;
    line-height: 1.2 !important;
    letter-spacing: 0 !important;
    text-transform: none !important;
}
.gradio-container label[data-testid="block-label"],
.gradio-container span[data-testid="block-info"],
.gradio-container [data-testid="block-title"],
.gradio-container .block-title {
    border: var(--block-label-border-width) solid #99c7ee !important;
    border-top: none !important;
    border-left: none !important;
    border-radius: var(--block-label-radius) !important;
    box-shadow: var(--block-label-shadow) !important;
    padding: var(--block-label-padding) !important;
}
.gradio-container label[data-testid="block-label"],
.gradio-container label[data-testid="block-label"] *,
.gradio-container span[data-testid="block-info"],
.gradio-container span[data-testid="block-info"] *,
.gradio-container [data-testid="block-title"],
.gradio-container [data-testid="block-title"] *,
.gradio-container .block-title,
.gradio-container .block-title * {
    font-weight: 600 !important;
}
.gradio-container .block label > span,
.gradio-container .block label > span *,
.gradio-container .form label > span,
.gradio-container .form label > span *,
.gradio-container label > span:first-child,
.gradio-container label > span:first-child * {
    font-weight: 600 !important;
}
.strong-label [data-testid="block-label"],
.strong-label [data-testid="block-label"] *,
.strong-label span[data-testid="block-info"],
.strong-label span[data-testid="block-info"] *,
.strong-label [data-testid="block-title"],
.strong-label [data-testid="block-title"] *,
.strong-label .block-label,
.strong-label .block-label *,
.strong-label .block-title,
.strong-label .block-title *,
.strong-label label > span:first-child,
.strong-label label > span:first-child * {
    font-weight: 600 !important;
}
.gradio-container .info-text,
.gradio-container .info-text * {
    font-weight: 400 !important;
}
.gradio-container input,
.gradio-container textarea,
.gradio-container select,
.gradio-container [role="textbox"],
.gradio-container [contenteditable="true"] {
    font-weight: 400 !important;
}
.gradio-container label[data-testid="block-label"] > span:first-child {
    display: none !important;
}

.generate-button {
    background: #6666FF !important;
    color: #ffffff !important;
    border: 1px solid #5555ee !important;
    font-family: Verdana, Geneva, sans-serif !important;
}
.generate-button:hover {
    background: #5555ee !important;
}

#playground-banner {
    padding: 0;
    border-radius: 0;
    margin-bottom: 18px;
    background: transparent;
    border: 0;
}
#playground-banner h1 {
    margin: 0 0 4px 0;
    font-size: 1.7rem;
    font-weight: 700;
    color: #0f172a;
    letter-spacing: 0;
}
#playground-banner .subtitle {
    margin: 0;
    color: #1e293b;
    font-size: 0.9rem;
}

.info-card {
    padding: 14px 18px;
    border-radius: 8px;
    border: 1px solid #99c7ee;
    border-left: 4px solid #2563eb;
    background: transparent;
    font-size: 0.86rem;
    line-height: 1.55;
    margin-bottom: 16px;
    box-sizing: border-box;
    color: #0f172a;
}
.info-card .card-title,
.info-card .notice-title {
    display: block;
    font-weight: 600;
    font-size: 0.92rem;
    color: #0f172a;
}
.info-card .card-title {
    margin-bottom: 4px;
}
.info-card .notice-title {
    margin-top: 8px;
    margin-bottom: 4px;
}
.info-card ol,
.info-card ul {
    margin: 0;
    padding-left: 18px;
}
.info-card li {
    margin: 2px 0;
}

.main-workspace {
    gap: 18px !important;
    align-items: stretch !important;
}

.prompt-column,
.synthesis-column {
    gap: 14px !important;
}

.control-row,
.settings-slider-row {
    gap: 14px !important;
}

.settings-card {
    margin-top: 2px !important;
}

.generate-button {
    margin-top: 2px !important;
    width: 100% !important;
    box-sizing: border-box !important;
    flex: 0 0 auto !important;
    min-height: 44px !important;
    padding-top: 10px !important;
    padding-bottom: 10px !important;
    font-size: 1rem !important;
    font-weight: 600 !important;
}

.output-audio {
    flex: 0 0 auto !important;
    min-height: 190px !important;
}
.output-audio audio {
    width: 100% !important;
}

@media (max-width: 768px) {
    .gradio-container {
        width: calc(100vw - 20px) !important;
    }

}

"""


def build_playground_theme(gr):
    return gr.themes.Soft(
        primary_hue="slate",
        secondary_hue="slate",
        neutral_hue="slate",
        radius_size="md",
        text_size="md",
        spacing_size="md",
        font=[gr.themes.GoogleFont("Inter"), "system-ui", "sans-serif"],
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="dots.tts Gradio app.")
    parser.add_argument("--host", default=DEFAULT_HOST, help="Server host")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help="Server port")
    parser.add_argument(
        "--execution-mode",
        choices=("generate", "generate_stream"),
        default=DEFAULT_EXECUTION_MODE,
        help="Runtime execution mode fixed for the app",
    )
    parser.add_argument(
        "--precision",
        default=DEFAULT_PRECISION,
        help="Inference precision fixed for the app runtime",
    )
    parser.add_argument(
        "--optimize",
        action="store_true",
        help="Enable runtime optimize acceleration",
    )
    parser.add_argument(
        "--model-name-or-path",
        default=None,
        help="Default model directory or Hugging Face repo id",
    )
    parser.add_argument(
        "--output-dir",
        default=str(DEFAULT_OUTPUT_DIR),
        help="Directory for generated wav outputs",
    )
    parser.add_argument(
        "--log-file",
        default=str(DEFAULT_LOG_FILE),
        help="Path to the Gradio log file",
    )
    parser.add_argument(
        "--output-retention-count",
        type=int,
        default=DEFAULT_OUTPUT_RETENTION,
        help="Maximum number of generated wav files to keep",
    )
    parser.add_argument(
        "--max-generate-length",
        type=int,
        default=DEFAULT_MAX_GENERATE_LENGTH,
        help="Maximum generation schedule length fixed for the app runtime",
    )
    parser.add_argument(
        "--default-prompt-name",
        default=DEFAULT_PROMPT_NAME,
        help="Default built-in voice preset name",
    )
    parser.add_argument(
        "--default-precision",
        default=DEFAULT_PRECISION,
        choices=["bfloat16", "float32", "float16"],
        help="Default precision selected in the UI",
    )
    parser.add_argument(
        "--default-num-steps",
        type=int,
        default=DEFAULT_NUM_STEPS,
        help="Default Num Steps selected in the UI",
    )
    parser.add_argument(
        "--default-guidance-scale",
        type=float,
        default=DEFAULT_GUIDANCE_SCALE,
        help="Default Guidance Scale selected in the UI",
    )
    parser.add_argument(
        "--default-speaker-scale",
        type=float,
        default=DEFAULT_SPEAKER_SCALE,
        help="Default Speaker Scale selected in the UI",
    )
    parser.add_argument(
        "--default-max-generate-length",
        type=int,
        default=DEFAULT_MAX_GENERATE_LENGTH,
        help="Default Max Generate Length selected in the UI",
    )
    parser.add_argument(
        "--skip-warmup",
        action="store_true",
        help="Start the Gradio server without running an initial synthesis warmup.",
    )
    return parser.parse_args(argv)


def build_startup_config_panel(gr, app_config) -> None:
    with gr.Accordion("启动固定参数", open=False):
        gr.Markdown("只读。修改这部分需要重启服务并传入新的启动参数。")
        gr.Textbox(
            label="Model",
            value=app_config.default_model_name_or_path,
            interactive=False,
        )
        with gr.Row():
            gr.Textbox(
                label="Execution Mode",
                value=app_config.execution_mode,
                interactive=False,
            )
            gr.Textbox(
                label="Precision",
                value=app_config.precision,
                interactive=False,
            )
        with gr.Row():
            gr.Number(
                label="Max Generate Length",
                value=app_config.max_generate_length,
                precision=0,
                interactive=False,
            )
            gr.Checkbox(
                label="Optimize",
                value=app_config.optimize,
                interactive=False,
            )


def build_demo(gr, app_config, app_service) -> "gr.Blocks":
    from apps.gradio.service import (
        GRADIO_SYNTHESIS_MODE_CHOICES,
        BatchSynthesisRequest,
        SynthesisRequest,
        TranscriptionRequest,
        build_prompt_choice_items,
        resolve_prompt_selection,
    )
    from dots_tts_t8.templates import (
        parse_project_template,
        parse_voice_library,
        save_project_template,
        save_voice_library,
    )
    from dots_tts_t8.timeline import (
        TIMELINE_HEADERS,
        cues_to_rows,
        load_timeline,
        render_timeline_html,
        save_timeline,
    )
    from dots_tts_t8.transcription import (
        DEFAULT_ALIGNER_MODEL,
        DEFAULT_ASR_MODEL,
    )

    sampling_controls = app_service.sampling_controls()
    sampling_locked = bool(sampling_controls["locked"])

    def select_prompt_preset(prompt_name: str):
        audio_path, prompt_text = resolve_prompt_selection(
            prompt_name,
            app_config.prompt_presets,
        )
        return audio_path, prompt_text

    def run_synthesis(
        text: str,
        synthesis_mode: str,
        prompt_audio_path: str | None,
        prompt_text: str,
        ode_method: str,
        num_steps: float,
        guidance_scale: float,
        speaker_scale: float,
        normalize_text: bool,
        seed: float,
        long_text_enabled: bool,
        max_segment_tokens: float,
        segment_gap_ms: float,
    ):
        resolved_synthesis_mode = synthesis_mode if DEBUG_GRADIO_ENABLED else "tts"
        request = SynthesisRequest(
            model_name_or_path=app_config.default_model_name_or_path,
            text=text,
            prompt_audio_path=prompt_audio_path,
            prompt_text=prompt_text,
            execution_mode=app_config.execution_mode,
            template_name=resolved_synthesis_mode,
            ode_method=ode_method,
            num_steps=int(num_steps),
            guidance_scale=float(guidance_scale),
            speaker_scale=float(speaker_scale),
            normalize_text=normalize_text,
            seed=int(seed),
            long_text_enabled=bool(long_text_enabled),
            max_segment_tokens=int(max_segment_tokens),
            segment_gap_ms=int(segment_gap_ms),
        )
        result = app_service.generate(request)
        return result.audio_path, result.metrics

    def run_project_synthesis(
        uploaded_files,
        local_paths: str,
        speaker_mapping: str,
        pronunciation: str,
        max_retries: float,
        resume: bool,
        prompt_audio_path: str | None,
        prompt_text: str,
        ode_method: str,
        num_steps: float,
        guidance_scale: float,
        speaker_scale: float,
        normalize_text: bool,
        seed: float,
        max_segment_tokens: float,
        segment_gap_ms: float,
        subtitle_fit_mode: str,
        audio_formats,
        enable_lufs: bool,
        target_lufs: float,
        video_file,
        retry_failed_only: bool,
    ):
        paths: list[str] = []
        for item in uploaded_files or []:
            if isinstance(item, str):
                paths.append(item)
            elif isinstance(item, dict) and item.get("path"):
                paths.append(str(item["path"]))
            elif getattr(item, "name", None):
                paths.append(str(item.name))
        paths.extend(
            line.strip() for line in (local_paths or "").splitlines() if line.strip()
        )
        video_path = None
        if isinstance(video_file, str):
            video_path = video_file
        elif isinstance(video_file, dict) and video_file.get("path"):
            video_path = str(video_file["path"])
        elif getattr(video_file, "name", None):
            video_path = str(video_file.name)
        base_request = SynthesisRequest(
            model_name_or_path=app_config.default_model_name_or_path,
            text="项目任务占位文本",
            prompt_audio_path=prompt_audio_path,
            prompt_text=prompt_text,
            execution_mode=app_config.execution_mode,
            template_name="tts",
            ode_method=ode_method,
            num_steps=int(num_steps),
            guidance_scale=float(guidance_scale),
            speaker_scale=float(speaker_scale),
            normalize_text=bool(normalize_text),
            seed=int(seed),
            long_text_enabled=True,
            max_segment_tokens=int(max_segment_tokens),
            segment_gap_ms=int(segment_gap_ms),
        )
        result = app_service.generate_batch(
            BatchSynthesisRequest(
                input_paths=tuple(paths),
                base_request=base_request,
                speaker_mapping=speaker_mapping,
                pronunciation=pronunciation,
                max_retries=int(max_retries),
                resume=bool(resume),
                retry_failed_only=bool(retry_failed_only),
                subtitle_fit_mode=subtitle_fit_mode,
                audio_formats=tuple(audio_formats or ["wav"]),
                target_lufs=float(target_lufs) if enable_lufs else None,
                video_path=video_path,
            )
        )
        return (
            result.preview_audio_path,
            result.archive_path,
            result.report,
            result.status,
        )

    def control_project_queue(action: str):
        return app_service.batch_control(action)

    template_root = app_config.output_dir / "templates"
    timeline_root = app_config.output_dir / "timelines"

    def uploaded_path(uploaded) -> str | None:
        if isinstance(uploaded, str):
            return uploaded
        if isinstance(uploaded, dict) and uploaded.get("path"):
            return str(uploaded["path"])
        return str(getattr(uploaded, "name", "") or "") or None

    def load_timeline_ui(audio_file, subtitle_file):
        subtitle_path = uploaded_path(subtitle_file)
        if not subtitle_path:
            raise ValueError("请选择 SRT、VTT 或时间轴 JSON。")
        rows = cues_to_rows(load_timeline(subtitle_path))
        preview = render_timeline_html(uploaded_path(audio_file), rows)
        return rows, preview, f"已载入 {len(rows)} 条字幕，可直接编辑表格。"

    def refresh_timeline_ui(audio_file, rows):
        preview = render_timeline_html(uploaded_path(audio_file), rows)
        return preview, "时间轴预览已刷新。"

    def save_timeline_ui(name: str, rows, format_name: str, audio_file):
        selected = save_timeline(timeline_root, name, rows, format_name)
        srt = (
            selected
            if str(format_name).lower() == "srt"
            else save_timeline(timeline_root, name, rows, "srt")
        )
        preview = render_timeline_html(uploaded_path(audio_file), rows)
        return (
            str(selected),
            str(srt),
            preview,
            f"时间轴已保存：`{selected.name}`",
        )

    def save_and_send_timeline_ui(name: str, rows, audio_file):
        srt = save_timeline(timeline_root, name, rows, "srt")
        preview = render_timeline_html(uploaded_path(audio_file), rows)
        return [str(srt)], str(srt), preview, f"已送入批量工程：`{srt.name}`"

    def run_transcription_ui(
        audio_file,
        language: str,
        diarize: bool,
        speaker_count: float,
        similarity_threshold: float,
        asr_model: str,
        aligner_model: str,
        device: str,
        release_after_run: bool,
    ):
        audio_path = uploaded_path(audio_file)
        if not audio_path:
            raise ValueError("请先上传需要转写的音频或视频音轨。")
        result = app_service.transcribe(
            TranscriptionRequest(
                audio_path=audio_path,
                language=(language or "").strip() or None,
                diarize=bool(diarize),
                speaker_count=int(speaker_count),
                speaker_similarity_threshold=float(similarity_threshold),
                asr_model=asr_model,
                aligner_model=(aligner_model or "").strip() or None,
                device=device,
                release_after_run=bool(release_after_run),
            )
        )
        return (
            result.rows,
            render_timeline_html(audio_path, result.rows),
            result.srt_path,
            result.json_path,
            result.report,
            result.status,
        )

    def save_voice_library_ui(name: str, mapping: str):
        path = save_voice_library(template_root, name, mapping or "{}")
        return str(path), f"音色库已保存：`{path.name}`"

    def import_voice_library_ui(uploaded):
        path = (
            uploaded if isinstance(uploaded, str) else getattr(uploaded, "name", None)
        )
        if not path:
            raise ValueError("请选择音色库 JSON。")
        library = parse_voice_library(path)
        return (
            json.dumps(library.voices, ensure_ascii=False, indent=2),
            f"已导入音色库：**{library.name}**，共 {len(library.voices)} 个角色。",
        )

    def save_project_template_ui(
        name: str,
        mapping: str,
        pronunciation_text: str,
        retries: float,
        resume_enabled: bool,
        fit_mode: str,
        formats,
        loudness_enabled: bool,
        loudness_target: float,
    ):
        path = save_project_template(
            template_root,
            name,
            voices=mapping or "{}",
            pronunciation=pronunciation_text,
            settings={
                "max_retries": int(retries),
                "resume": bool(resume_enabled),
                "subtitle_fit_mode": fit_mode,
                "audio_formats": list(formats or ["wav"]),
                "enable_lufs": bool(loudness_enabled),
                "target_lufs": float(loudness_target),
            },
        )
        return str(path), f"工程模板已保存：`{path.name}`"

    def import_project_template_ui(uploaded):
        path = (
            uploaded if isinstance(uploaded, str) else getattr(uploaded, "name", None)
        )
        if not path:
            raise ValueError("请选择工程模板 JSON。")
        template = parse_project_template(path)
        settings = template.settings
        return (
            json.dumps(template.voices, ensure_ascii=False, indent=2),
            template.pronunciation,
            int(settings.get("max_retries", 2)),
            bool(settings.get("resume", True)),
            str(settings.get("subtitle_fit_mode", "shrink")),
            list(settings.get("audio_formats", ["wav"])),
            bool(settings.get("enable_lufs", False)),
            float(settings.get("target_lufs", -16.0)),
            f"已导入工程模板：**{template.name}**。",
        )

    show_prompt_preset = bool(app_config.prompt_presets)

    with gr.Blocks(title="dots.tts") as demo:
        gr.HTML(
            "<style>\n"
            + PLAYGROUND_CSS
            + "\n</style>\n"
            + """
            <div id="playground-banner">
              <h1>dots.tts</h1>
              <p class="subtitle">Fully-continuous Autoregressive TTS · 48 kHz · Voice Cloning</p>
            </div>
            """,
        )

        gr.HTML(
            """
            <div class="info-card">
              <span class="card-title">使用说明 · Instructions</span>
              <ol>
                <li>上传参考音频并填写对应转写文本 · Upload prompt audio and fill in its transcript.</li>
                <li>在文本框中输入要合成的内容；可用 <code>&lt;pause=800ms&gt;</code> 插入停顿。</li>
                <li>点击 <b>Generate</b> 合成声音 · Click <b>Generate</b> to synthesize speech.</li>
              </ol>
            </div>
            """,
        )

        with gr.Row(equal_height=True, elem_classes="main-workspace"):
            with gr.Column(scale=1, min_width=480, elem_classes="prompt-column"):
                prompt_preset = gr.Dropdown(
                    label="音色 · Voice Preset",
                    choices=build_prompt_choice_items(app_config.prompt_presets),
                    value=app_config.default_prompt_name,
                    info="内置音色clone样本；选择后自动填入参考音频与转写。",
                    elem_id="voice-preset-dropdown",
                    elem_classes="strong-label",
                    visible=show_prompt_preset,
                )
                prompt_audio_path = gr.Audio(
                    label="参考音频 · Prompt Audio",
                    sources=["upload"],
                    type="filepath",
                    value=app_config.default_prompt_audio_path,
                    elem_classes="strong-label",
                )
                prompt_text = gr.Textbox(
                    label="参考音频转写 · Prompt Text",
                    lines=5,
                    value=app_config.default_prompt_text,
                    placeholder="Prompt audio 对应的文本转写（continuation cloning 必填）",
                    elem_classes="strong-label",
                )

            with gr.Column(scale=1, min_width=480, elem_classes="synthesis-column"):
                text = gr.Textbox(
                    label="待合成文本 · Text",
                    lines=5,
                    max_lines=8,
                    value=DEFAULT_INPUT_TEXT,
                    placeholder="输入待合成的文本",
                    elem_classes="strong-label",
                )
                with gr.Accordion(
                    "⚙️ Settings", open=False, elem_classes="settings-card"
                ):
                    if sampling_locked:
                        gr.Textbox(
                            label="Solver",
                            value=str(sampling_controls["solver"]),
                            interactive=False,
                        )
                    with gr.Row(elem_classes="settings-slider-row"):
                        num_steps = gr.Slider(
                            label="Num Steps",
                            minimum=1,
                            maximum=32,
                            step=1,
                            value=sampling_controls["num_steps"],
                            interactive=not sampling_locked,
                        )
                    with gr.Row(elem_classes="settings-slider-row"):
                        guidance_scale = gr.Slider(
                            label="Guidance Scale",
                            minimum=0.0 if sampling_locked else 1.0,
                            maximum=3.0,
                            step=0.1,
                            value=sampling_controls["guidance_scale"],
                            interactive=not sampling_locked,
                        )
                    with gr.Row(elem_classes="control-row"):
                        seed = gr.Number(
                            label="Seed",
                            value=DEFAULT_SEED,
                            precision=0,
                            scale=1,
                            min_width=180,
                        )
                        normalize_text = gr.Checkbox(
                            label=(
                                "Normalize Text"
                                if TEXT_NORMALIZATION_AVAILABLE
                                else "Normalize Text · Windows runtime unavailable"
                            ),
                            value=False,
                            interactive=TEXT_NORMALIZATION_AVAILABLE,
                            info=(
                                None
                                if TEXT_NORMALIZATION_AVAILABLE
                                else "Please expand numbers and units before synthesis."
                            ),
                            scale=1,
                            min_width=180,
                        )
                    with gr.Row(elem_classes="control-row"):
                        long_text_enabled = gr.Checkbox(
                            label="智能长文本分段",
                            value=True,
                            info="短文本保持单段；长文本按模型 token 数分段后拼接。",
                            scale=1,
                            min_width=180,
                        )
                        max_segment_tokens = gr.Number(
                            label="每段最大 Tokens",
                            value=120,
                            precision=0,
                            minimum=16,
                            maximum=512,
                            scale=1,
                            min_width=180,
                        )
                        segment_gap_ms = gr.Number(
                            label="自动段间停顿（毫秒）",
                            value=200,
                            precision=0,
                            minimum=0,
                            maximum=10000,
                            scale=1,
                            min_width=180,
                        )
                generate = gr.Button(
                    "Generate",
                    variant="primary",
                    size="lg",
                    elem_classes="generate-button",
                )
                audio_out = gr.Audio(
                    label="生成音频 · Output",
                    type="filepath",
                    elem_classes="output-audio",
                )
                with gr.Accordion(
                    "🎧 自动转写 · 可视化字幕时间轴",
                    open=False,
                    elem_classes="settings-card",
                ):
                    gr.Markdown(
                        "Qwen3-ASR 负责多语种转写，ForcedAligner 生成字/词时间戳；"
                        "可选 CAM++ 说话人分离。首次使用默认模型需下载约 3.7 GB。"
                    )
                    timeline_audio = gr.Audio(
                        label="待转写/对齐音频",
                        sources=["upload"],
                        type="filepath",
                    )
                    timeline_import = gr.File(
                        label="载入已有 SRT / VTT / 时间轴 JSON",
                        file_types=[".srt", ".vtt", ".json"],
                        type="filepath",
                    )
                    with gr.Row():
                        timeline_load = gr.Button("载入已有字幕")
                        timeline_refresh = gr.Button("刷新波形预览")
                        timeline_transcribe = gr.Button(
                            "ASR 自动转写", variant="primary"
                        )
                    with gr.Accordion("ASR 与说话人设置", open=False):
                        with gr.Row():
                            asr_language = gr.Dropdown(
                                label="识别语言",
                                choices=[
                                    ("自动检测", ""),
                                    ("中文", "Chinese"),
                                    ("英语", "English"),
                                    ("粤语", "Cantonese"),
                                    ("日语", "Japanese"),
                                    ("韩语", "Korean"),
                                ],
                                value="",
                                allow_custom_value=True,
                            )
                            asr_device = gr.Dropdown(
                                label="ASR 设备",
                                choices=["auto", "cuda:0", "cpu"],
                                value="auto",
                                allow_custom_value=True,
                            )
                        with gr.Row():
                            asr_diarize = gr.Checkbox(
                                label="启用说话人分离", value=True
                            )
                            asr_speaker_count = gr.Number(
                                label="说话人数（0=自动）",
                                value=0,
                                precision=0,
                                minimum=0,
                                maximum=32,
                            )
                            asr_similarity = gr.Slider(
                                label="同一说话人相似度阈值",
                                minimum=0.4,
                                maximum=0.95,
                                step=0.01,
                                value=0.72,
                            )
                        asr_model = gr.Textbox(
                            label="ASR 模型或本地目录",
                            value=DEFAULT_ASR_MODEL,
                        )
                        aligner_model = gr.Textbox(
                            label="ForcedAligner 模型或本地目录",
                            value=DEFAULT_ALIGNER_MODEL,
                        )
                        asr_release = gr.Checkbox(
                            label="转写后立即释放 ASR 显存",
                            value=False,
                            info="开始 TTS 时也会自动释放 ASR；连续转写可保持关闭。",
                        )
                    timeline_table = gr.Dataframe(
                        headers=list(TIMELINE_HEADERS),
                        datatype=["number", "number", "number", "str", "str"],
                        row_count=1,
                        interactive=True,
                        wrap=True,
                        label="可编辑字幕时间轴",
                    )
                    timeline_preview = gr.HTML(label="波形与字幕轨道")
                    with gr.Row():
                        timeline_name = gr.Textbox(label="时间轴名称", value="我的字幕")
                        timeline_format = gr.Dropdown(
                            label="保存格式",
                            choices=["srt", "vtt", "json"],
                            value="srt",
                        )
                    with gr.Row():
                        timeline_save = gr.Button("保存时间轴")
                        timeline_send = gr.Button("保存并送入批量工程")
                    timeline_export = gr.File(label="时间轴导出文件")
                    timeline_srt_path = gr.Textbox(
                        label="工程 SRT 路径", interactive=False
                    )
                    timeline_json = gr.File(label="ASR 结构化报告 JSON")
                    timeline_report = gr.JSON(label="ASR / 时间轴报告")
                    timeline_status = gr.Markdown()
                with gr.Accordion(
                    "🎬 字幕 · 多角色 · 批量工程",
                    open=False,
                    elem_classes="settings-card",
                ):
                    gr.Markdown(
                        "上传 TXT/SRT/VTT，或逐行填写本地文件/文件夹。"
                        "每个字幕条目/文本段独立重试并写入 checkpoint；"
                        "再次运行可自动续做。"
                    )
                    project_files = gr.File(
                        label="工程文件 · TXT / SRT / VTT",
                        file_count="multiple",
                        file_types=[".txt", ".srt", ".vtt"],
                        type="filepath",
                    )
                    project_local_paths = gr.Textbox(
                        label="本地文件或文件夹路径（每行一个）",
                        lines=3,
                        placeholder="D:\\配音项目\\字幕\nD:\\配音项目\\chapter01.txt",
                    )
                    speaker_mapping = gr.Textbox(
                        label="角色音色映射 JSON",
                        lines=6,
                        placeholder=(
                            '{"旁白":"female", '
                            '"小明":{"preset":"child"}, '
                            '"角色C":{"audio":"D:/voices/c.wav", '
                            '"transcript":"参考音频转写","language":"ZH"}}'
                        ),
                        info=(
                            "字幕使用 [旁白] 文本、旁白：文本或 <v 旁白>文本标注角色；"
                            "未映射角色使用左侧默认音色。"
                        ),
                    )
                    pronunciation = gr.Textbox(
                        label="发音词典 · 数字/人名覆盖",
                        lines=5,
                        placeholder=(
                            "2026 => 二零二六\n张三 => 章三\n"
                            '也支持 JSON：{"T8":"T 八"}'
                        ),
                    )
                    with gr.Row(elem_classes="control-row"):
                        project_max_retries = gr.Number(
                            label="单段重试次数",
                            value=2,
                            precision=0,
                            minimum=0,
                            maximum=10,
                        )
                        project_resume = gr.Checkbox(
                            label="断点续做",
                            value=True,
                            info="复用已成功段落，仅继续失败或未完成段落。",
                        )
                        subtitle_fit_mode = gr.Dropdown(
                            label="字幕时长适配",
                            choices=[
                                ("仅压缩超长语音（推荐）", "shrink"),
                                ("全部拉伸到字幕时长", "fit"),
                                ("保持原时长", "none"),
                                ("超长直接裁剪", "trim"),
                            ],
                            value="shrink",
                            info="变速保持音高；报告保留原时长和变速率。",
                        )
                    with gr.Row(elem_classes="control-row"):
                        audio_formats = gr.CheckboxGroup(
                            label="音频导出格式",
                            choices=["wav", "mp3", "flac"],
                            value=["wav"],
                        )
                        enable_lufs = gr.Checkbox(
                            label="LUFS 响度标准化",
                            value=False,
                            info="使用 EBU R128 两遍 loudnorm。",
                        )
                        target_lufs = gr.Number(
                            label="目标 LUFS",
                            value=-16.0,
                            minimum=-36.0,
                            maximum=-5.0,
                        )
                    project_video = gr.File(
                        label="可选视频 · 自动替换音轨",
                        file_count="single",
                        file_types=["video"],
                        type="filepath",
                    )
                    with gr.Accordion("🎭 音色库 · 工程模板", open=False):
                        template_name = gr.Textbox(
                            label="保存名称", value="我的配音工程"
                        )
                        with gr.Row():
                            voice_library_import = gr.File(
                                label="导入音色库 JSON",
                                file_types=[".json"],
                                type="filepath",
                            )
                            voice_library_export = gr.File(label="导出的音色库")
                        with gr.Row():
                            import_voice_library = gr.Button("导入音色库")
                            save_voice_library_button = gr.Button("保存音色库")
                        with gr.Row():
                            project_template_import = gr.File(
                                label="导入工程模板 JSON",
                                file_types=[".json"],
                                type="filepath",
                            )
                            project_template_export = gr.File(label="导出的工程模板")
                        with gr.Row():
                            import_project_template = gr.Button("导入工程模板")
                            save_project_template_button = gr.Button("保存工程模板")
                    project_generate = gr.Button(
                        "开始字幕 / 批量工程",
                        variant="primary",
                        size="lg",
                    )
                    with gr.Row():
                        project_pause = gr.Button("暂停队列")
                        project_resume_button = gr.Button("继续队列")
                        project_cancel = gr.Button("取消队列", variant="stop")
                        project_retry_failed = gr.Button("只重跑失败项")
                    project_status = gr.Markdown()
                    project_audio = gr.Audio(
                        label="首个工程预览",
                        type="filepath",
                    )
                    project_archive = gr.File(label="批量工程 ZIP")
                    project_report = gr.JSON(label="工程报告与时间轴")

        if DEBUG_GRADIO_ENABLED:
            with gr.Accordion("Debug", open=False):
                synthesis_mode = gr.Dropdown(
                    label="SynthesisMode",
                    choices=list(GRADIO_SYNTHESIS_MODE_CHOICES),
                    value="tts",
                    info="选择合成模式；界面显示名会自动映射到 runtime 对应模板。",
                )
                ode_method = gr.Textbox(
                    label="ODE Method",
                    value=sampling_controls["ode_method"],
                    lines=1,
                    interactive=not sampling_locked,
                )
                speaker_scale = gr.Slider(
                    label="Speaker Scale",
                    minimum=0.0,
                    maximum=3.0,
                    step=0.1,
                    value=app_config.default_speaker_scale,
                    info="说话人 x-vector 强度",
                )
                metrics = gr.JSON(label="Metrics", value=app_service.metadata())
                build_startup_config_panel(gr, app_config)
        else:
            synthesis_mode = gr.State(value="tts")
            ode_method = gr.State(value=sampling_controls["ode_method"])
            speaker_scale = gr.State(value=app_config.default_speaker_scale)
            metrics = gr.State(value={})

        generate.click(
            fn=run_synthesis,
            inputs=[
                text,
                synthesis_mode,
                prompt_audio_path,
                prompt_text,
                ode_method,
                num_steps,
                guidance_scale,
                speaker_scale,
                normalize_text,
                seed,
                long_text_enabled,
                max_segment_tokens,
                segment_gap_ms,
            ],
            outputs=[audio_out, metrics],
            concurrency_limit=1,
        )
        normal_retry_state = gr.State(value=False)
        failed_retry_state = gr.State(value=True)
        project_base_inputs = [
            project_files,
            project_local_paths,
            speaker_mapping,
            pronunciation,
            project_max_retries,
            project_resume,
            prompt_audio_path,
            prompt_text,
            ode_method,
            num_steps,
            guidance_scale,
            speaker_scale,
            normalize_text,
            seed,
            max_segment_tokens,
            segment_gap_ms,
            subtitle_fit_mode,
            audio_formats,
            enable_lufs,
            target_lufs,
            project_video,
        ]
        project_outputs = [
            project_audio,
            project_archive,
            project_report,
            project_status,
        ]
        project_generate.click(
            fn=run_project_synthesis,
            inputs=[*project_base_inputs, normal_retry_state],
            outputs=project_outputs,
            concurrency_limit=1,
        )
        project_retry_failed.click(
            fn=run_project_synthesis,
            inputs=[*project_base_inputs, failed_retry_state],
            outputs=project_outputs,
            concurrency_limit=1,
        )
        project_pause.click(
            fn=lambda: control_project_queue("pause"),
            outputs=[project_status],
            concurrency_limit=4,
        )
        project_resume_button.click(
            fn=lambda: control_project_queue("resume"),
            outputs=[project_status],
            concurrency_limit=4,
        )
        project_cancel.click(
            fn=lambda: control_project_queue("cancel"),
            outputs=[project_status],
            concurrency_limit=4,
        )
        save_voice_library_button.click(
            fn=save_voice_library_ui,
            inputs=[template_name, speaker_mapping],
            outputs=[voice_library_export, project_status],
        )
        import_voice_library.click(
            fn=import_voice_library_ui,
            inputs=[voice_library_import],
            outputs=[speaker_mapping, project_status],
        )
        save_project_template_button.click(
            fn=save_project_template_ui,
            inputs=[
                template_name,
                speaker_mapping,
                pronunciation,
                project_max_retries,
                project_resume,
                subtitle_fit_mode,
                audio_formats,
                enable_lufs,
                target_lufs,
            ],
            outputs=[project_template_export, project_status],
        )
        import_project_template.click(
            fn=import_project_template_ui,
            inputs=[project_template_import],
            outputs=[
                speaker_mapping,
                pronunciation,
                project_max_retries,
                project_resume,
                subtitle_fit_mode,
                audio_formats,
                enable_lufs,
                target_lufs,
                project_status,
            ],
        )
        timeline_load.click(
            fn=load_timeline_ui,
            inputs=[timeline_audio, timeline_import],
            outputs=[timeline_table, timeline_preview, timeline_status],
            concurrency_limit=1,
        )
        timeline_refresh.click(
            fn=refresh_timeline_ui,
            inputs=[timeline_audio, timeline_table],
            outputs=[timeline_preview, timeline_status],
            concurrency_limit=1,
        )
        timeline_transcribe.click(
            fn=run_transcription_ui,
            inputs=[
                timeline_audio,
                asr_language,
                asr_diarize,
                asr_speaker_count,
                asr_similarity,
                asr_model,
                aligner_model,
                asr_device,
                asr_release,
            ],
            outputs=[
                timeline_table,
                timeline_preview,
                timeline_srt_path,
                timeline_json,
                timeline_report,
                timeline_status,
            ],
            concurrency_limit=1,
        )
        timeline_save.click(
            fn=save_timeline_ui,
            inputs=[
                timeline_name,
                timeline_table,
                timeline_format,
                timeline_audio,
            ],
            outputs=[
                timeline_export,
                timeline_srt_path,
                timeline_preview,
                timeline_status,
            ],
        )
        timeline_send.click(
            fn=save_and_send_timeline_ui,
            inputs=[timeline_name, timeline_table, timeline_audio],
            outputs=[
                project_files,
                timeline_srt_path,
                timeline_preview,
                timeline_status,
            ],
        )
        prompt_preset.change(
            fn=select_prompt_preset,
            inputs=[prompt_preset],
            outputs=[prompt_audio_path, prompt_text],
            concurrency_limit=1,
        )

    return demo.queue(default_concurrency_limit=4, max_size=16)


def main() -> None:
    args = parse_args()
    import gradio as gr
    from loguru import logger

    from apps.gradio.service import GradioAppService, build_gradio_app_config
    from dots_tts.utils.logging import configure_logging

    configure_logging(log_file=args.log_file)
    logger.info(
        "Gradio app starting: host={} port={} model_name_or_path={} output_dir={} "
        "log_file={} output_retention_count={} max_generate_length={} execution_mode={} precision={} optimize={} "
        "default_prompt_name={} skip_warmup={}",
        args.host,
        args.port,
        args.model_name_or_path,
        args.output_dir,
        args.log_file,
        args.output_retention_count,
        args.max_generate_length,
        args.execution_mode,
        args.precision,
        args.optimize,
        args.default_prompt_name,
        args.skip_warmup,
    )
    app_config = build_gradio_app_config(
        host=args.host,
        port=args.port,
        execution_mode=args.execution_mode,
        precision=args.precision,
        optimize=args.optimize,
        model_name_or_path=args.model_name_or_path,
        output_dir=Path(args.output_dir),
        output_retention_count=args.output_retention_count,
        max_generate_length=args.max_generate_length,
        default_prompt_name=args.default_prompt_name,
        default_precision=args.default_precision,
        default_num_steps=args.default_num_steps,
        default_guidance_scale=args.default_guidance_scale,
        default_speaker_scale=args.default_speaker_scale,
        default_max_generate_length=args.default_max_generate_length,
    )
    app_service = GradioAppService(app_config)
    if args.skip_warmup:
        logger.info("Gradio app warmup skipped by --skip-warmup.")
    else:
        warmup_metrics = app_service.warmup()
        logger.info("Gradio app warmup metrics: {}", warmup_metrics)
    demo = build_demo(gr, app_config, app_service)
    logger.info(
        "Gradio app ready: host={} port={} execution_mode={} precision={} optimize={} default_model_name_or_path={}",
        app_config.host,
        app_config.port,
        app_config.execution_mode,
        app_config.precision,
        app_config.optimize,
        app_config.default_model_name_or_path,
    )
    demo.launch(
        server_name=app_config.host,
        server_port=app_config.port,
        theme=build_playground_theme(gr),
        css=PLAYGROUND_CSS,
    )


if __name__ == "__main__":
    main()
