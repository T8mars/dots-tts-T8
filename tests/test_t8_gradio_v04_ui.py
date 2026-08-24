from __future__ import annotations

import json

import pytest


def test_gradio_v04_project_controls_build(tmp_path) -> None:
    gr = pytest.importorskip("gradio")
    from apps.gradio.app import build_demo
    from apps.gradio.service import build_gradio_app_config

    class FakeService:
        @staticmethod
        def sampling_controls():
            return {
                "locked": False,
                "ode_method": "euler",
                "num_steps": 10,
                "guidance_scale": 1.2,
            }

        @staticmethod
        def batch_control(action: str) -> str:
            return action

    config = build_gradio_app_config(
        model_name_or_path="dummy-model",
        output_dir=tmp_path / "outputs",
    )
    demo = build_demo(gr, config, FakeService())
    serialized = json.dumps(demo.get_config_file(), ensure_ascii=False, default=str)
    for label in (
        "字幕时长适配",
        "LUFS 响度标准化",
        "暂停队列",
        "只重跑失败项",
        "音色库",
        "工程模板",
        "自动替换音轨",
        "ASR 自动转写",
        "可编辑字幕时间轴",
        "启用说话人分离",
        "保存并送入批量工程",
    ):
        assert label in serialized
