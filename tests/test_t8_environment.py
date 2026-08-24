from __future__ import annotations

from dots_tts_t8.environment import inspect_environment, recommend_vram


def test_environment_probe_can_run_without_importing_torch() -> None:
    report = inspect_environment(import_torch=False)

    assert report.python
    assert report.executable
    assert report.torch_cuda_available is False
    assert "torch" in report.packages
    assert "einops" in report.packages


def test_vram_recommendations_cover_release_profiles() -> None:
    gib = 1024**3
    assert recommend_vram(6 * gib)["profile"] == "limited"
    assert recommend_vram(10 * gib)["profile"] == "low"
    assert recommend_vram(14 * gib)["profile"] == "balanced"
    assert recommend_vram(24 * gib)["profile"] == "quality"
    constrained = recommend_vram(24 * gib, 4 * gib)
    assert constrained["warnings"]
    assert constrained["heuristic"] is True
