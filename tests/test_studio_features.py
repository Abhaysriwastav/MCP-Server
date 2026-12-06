"""Tests for face tracking, silence removal, multi-language dubbing, edit builder, and ZIP bundle."""

from __future__ import annotations

import asyncio
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

from video_mcp.config import Settings
from video_mcp.context import AppContext
from video_mcp.dashboard.ui import DASHBOARD_HTML
from video_mcp.media.face_tracker import estimate_face_center_x_sync
from video_mcp.media.pipeline import _reframe_filter, _subtitle_force_style
from video_mcp.media.social_kit import generate_social_kit
from video_mcp.media.translator import translate_segments
from video_mcp.models import TranscriptSegment
from video_mcp.tools import editing, ingest

HAS_FFMPEG = shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


class TestStudioFeatures(unittest.TestCase):
    def test_reframe_filter_uses_focus_x(self) -> None:
        flt = _reframe_filter(1080, 1920, mode="crop", focus_x=0.25)
        self.assertIn("iw*0.2500-540.0", flt)

    def test_face_tracker_returns_center_fallback_on_missing_file(self) -> None:
        self.assertEqual(estimate_face_center_x_sync(Path("/nonexistent/video.mp4")), 0.5)

    def test_translate_segments_preserves_timestamps(self) -> None:
        segs = [TranscriptSegment(start=1.0, end=3.0, text="Hello world")]
        with patch(
            "video_mcp.media.translator.translate_text",
            new=AsyncMock(return_value="Hola mundo"),
        ):
            out = asyncio.run(translate_segments(segs, target_language="es", source_language="en"))
        self.assertEqual(len(out), 1)
        self.assertEqual(out[0].text, "Hola mundo")
        self.assertEqual(out[0].start, 1.0)
        self.assertEqual(out[0].end, 3.0)

    def test_dashboard_contains_edit_builder_and_bundle_download(self) -> None:
        self.assertIn("Visual Edit Builder", DASHBOARD_HTML)
        self.assertIn("submitCustomEdit()", DASHBOARD_HTML)
        self.assertIn("bundle.zip", DASHBOARD_HTML)

    @unittest.skipUnless(HAS_FFMPEG, "ffmpeg and ffprobe required for silence removal test")
    def test_remove_silences_and_smart_crop_end_to_end(self) -> None:
        async def _run() -> None:
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp).resolve()
                input_dir = tmp_path / "inputs"
                input_dir.mkdir()
                clip_path = input_dir / "with_silence.mp4"
                # 0.8s tone -> 1.0s silence -> 0.8s tone = 2.6s total
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                        "-f", "lavfi", "-i", "testsrc=duration=2.6:size=640x360:rate=30",
                        "-f", "lavfi", "-i", "sine=frequency=440:duration=0.8",
                        "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100:d=1.0",
                        "-f", "lavfi", "-i", "sine=frequency=523:duration=0.8",
                        "-filter_complex", "[1:a][2:a][3:a]concat=n=3:v=0:a=1[aout]",
                        "-map", "0:v", "-map", "[aout]",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                        str(clip_path),
                    ],
                    check=True,
                )

                cfg = Settings(
                    workspace_dir=tmp_path / "ws",
                    db_path=tmp_path / "ws" / "video.db",
                    allowed_local_roots=[input_dir, tmp_path / "ws"],
                    release_dir=tmp_path / "ws" / "releases",
                )
                app = AppContext.create(cfg)
                try:
                    ing = await ingest.ingest_source(app, str(clip_path))
                    sid = ing["source"]["source_id"]

                    created = editing.create_edit_job(
                        app,
                        title="No Silence + Smart Crop",
                        source_ids=[sid],
                        operations=[
                            {"op": "remove_silences", "noise_db": -35.0, "min_silence_sec": 0.5},
                            {"op": "smart_crop", "enabled": True},
                        ],
                        output_profile="vertical_9x16",
                    )
                    rendered = await editing.render_edit_job(app, created["job"]["job_id"])
                    v_art = next(
                        a for a in rendered["job"]["artifacts"] if a["kind"] == "video_9x16"
                    )
                    out_dur = float(v_art["metadata"]["probe"]["duration_sec"])
                    # Original was 2.6s with 1.0s silence; trimmed output should be noticeably shorter
                    self.assertLess(out_dur, 2.2)
                finally:
                    app.close()

        asyncio.run(_run())

    def test_social_kit_generates_chapters_titles_and_hashtags(self) -> None:
        segs = [
            TranscriptSegment(start=0.0, end=5.0, text="Welcome to the studio workflow"),
            TranscriptSegment(start=32.0, end=38.0, text="Smart face tracking keeps subjects centered"),
        ]
        kit = generate_social_kit(segs, "AI Video Studio")
        self.assertEqual(len(kit["chapters"]), 2)
        self.assertEqual(kit["chapters"][0]["time"], "00:00")
        self.assertEqual(kit["chapters"][1]["time"], "00:32")
        self.assertEqual(len(kit["viral_titles"]), 3)
        self.assertIn("#shorts", kit["hashtags"])
        self.assertIn("Chapters:", kit["youtube_description"])

    def test_subtitle_force_style_supports_color_position_and_bg(self) -> None:
        style = _subtitle_force_style(
            font_size=26, font_color="yellow", highlight_bg=False, position="top"
        )
        self.assertIn("FontSize=26", style)
        self.assertIn("PrimaryColour=&H0000FFFF", style)
        self.assertIn("Alignment=8", style)
        self.assertIn("BorderStyle=1", style)

    def test_dashboard_contains_all_new_studio_controls(self) -> None:
        for token in (
            "builder-916-guide",
            "builder-caption-preview",
            "builder-bgm-source",
            "builder-wm-source",
            "builder-color",
            "builder-montage-list",
            "upload-color",
        ):
            self.assertIn(token, DASHBOARD_HTML)

    @unittest.skipUnless(HAS_FFMPEG, "ffmpeg/ffprobe required")
    def test_color_preset_bgm_and_crossfade_end_to_end(self) -> None:
        async def _run() -> None:
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                clip1 = tmp_path / "clip1.mp4"
                clip2 = tmp_path / "clip2.mp4"
                bgm = tmp_path / "bgm.wav"
                for clip, freq in ((clip1, 440), (clip2, 554)):
                    subprocess.run(
                        [
                            "ffmpeg", "-y",
                            "-f", "lavfi", "-i", "testsrc=duration=1.5:size=320x240:rate=24",
                            "-f", "lavfi", "-i", f"sine=frequency={freq}:duration=1.5",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                            str(clip),
                        ],
                        check=True,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                    )
                subprocess.run(
                    [
                        "ffmpeg", "-y",
                        "-f", "lavfi", "-i", "sine=frequency=220:duration=2.0",
                        str(bgm),
                    ],
                    check=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                cfg = Settings(
                    workspace_dir=tmp_path / "ws",
                    db_path=tmp_path / "ws" / "video.db",
                    release_dir=tmp_path / "rel",
                    allowed_local_roots=[tmp_path],
                )
                app = AppContext.create(cfg)
                try:
                    s1 = (await ingest.ingest_source(app, str(clip1)))["source"]["source_id"]
                    s2 = (await ingest.ingest_source(app, str(clip2)))["source"]["source_id"]
                    s_bgm = (await ingest.ingest_source(app, str(bgm)))["source"]["source_id"]

                    created = editing.create_edit_job(
                        app,
                        title="Montage + Color + BGM",
                        source_ids=[s1, s2],
                        operations=[
                            {"op": "crossfade_merge", "transition_sec": 0.4},
                            {"op": "color_preset", "preset": "cinematic"},
                            {"op": "background_music", "audio_source_id": s_bgm, "music_volume": 0.2, "ducking": True},
                        ],
                        output_profile="landscape_16x9",
                    )
                    rendered = await editing.render_edit_job(app, created["job"]["job_id"])
                    kinds = {a["kind"] for a in rendered["job"]["artifacts"]}
                    self.assertIn("video_16x9", kinds)
                    self.assertIn("social_kit", kinds)
                finally:
                    app.close()

        asyncio.run(_run())

    @unittest.skipUnless(HAS_FFMPEG, "ffmpeg/ffprobe required")
    def test_text_overlay_pillow_fallback_when_drawtext_missing(self) -> None:
        async def _run() -> None:
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                clip = tmp_path / "sample.mp4"
                subprocess.run(
                    [
                        "ffmpeg", "-y",
                        "-f", "lavfi", "-i", "testsrc=duration=1.2:size=320x240:rate=24",
                        "-f", "lavfi", "-i", "sine=frequency=440:duration=1.2",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                        str(clip),
                    ],
                    check=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                cfg = Settings(
                    workspace_dir=tmp_path / "ws",
                    db_path=tmp_path / "ws" / "video.db",
                    release_dir=tmp_path / "rel",
                    allowed_local_roots=[tmp_path],
                )
                app = AppContext.create(cfg)
                try:
                    sid = (await ingest.ingest_source(app, str(clip)))["source"]["source_id"]
                    created = editing.create_edit_job(
                        app,
                        title="Hook Overlay Fallback",
                        source_ids=[sid],
                        operations=[
                            {"op": "text_overlay", "text": "GTA VI Viral Hook!", "position": "top"}
                        ],
                        output_profile="vertical_9x16",
                    )
                    with patch.object(app.runner, "has_filter", return_value=False):
                        rendered = await editing.render_edit_job(app, created["job"]["job_id"])
                    kinds = {a["kind"] for a in rendered["job"]["artifacts"]}
                    self.assertIn("video_9x16", kinds)
                finally:
                    app.close()

        asyncio.run(_run())

    @unittest.skipUnless(HAS_FFMPEG, "ffmpeg/ffprobe required")
    def test_far_person_body_triggers_smart_body_framing(self) -> None:
        from video_mcp.media.face_tracker import SubjectFocus

        async def _run() -> None:
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                clip = tmp_path / "far_body.mp4"
                subprocess.run(
                    [
                        "ffmpeg", "-y",
                        "-f", "lavfi", "-i", "testsrc=duration=1.0:size=640x360:rate=24",
                        "-f", "lavfi", "-i", "sine=frequency=440:duration=1.0",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                        str(clip),
                    ],
                    check=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                cfg = Settings(
                    workspace_dir=tmp_path / "ws",
                    db_path=tmp_path / "ws" / "video.db",
                    release_dir=tmp_path / "rel",
                    allowed_local_roots=[tmp_path],
                )
                app = AppContext.create(cfg)
                try:
                    sid = (await ingest.ingest_source(app, str(clip)))["source"]["source_id"]
                    created = editing.create_edit_job(
                        app,
                        title="Far Person Body Frame",
                        source_ids=[sid],
                        operations=[{"op": "smart_crop", "enabled": True, "layout": "crop"}],
                        output_profile="vertical_9x16",
                    )
                    far_subject = SubjectFocus(
                        focus_x=0.32,
                        focus_y=0.45,
                        span_x=0.42,
                        span_y=0.25,
                        far_or_wide=True,
                        detected_kind="body",
                    )
                    with patch(
                        "video_mcp.media.pipeline.estimate_subject_focus",
                        new=AsyncMock(return_value=far_subject),
                    ):
                        rendered = await editing.render_edit_job(app, created["job"]["job_id"])
                    v_art = next(a for a in rendered["job"]["artifacts"] if a["kind"] == "video_9x16")
                    self.assertEqual(v_art["metadata"]["width"], 1080)
                    self.assertEqual(v_art["metadata"]["height"], 1920)
                finally:
                    app.close()

        asyncio.run(_run())

    @unittest.skipUnless(HAS_FFMPEG, "ffmpeg/ffprobe required")
    def test_thumbnail_normalizes_anamorphic_sar_and_avoids_black_fade_in(self) -> None:
        from PIL import Image, ImageStat

        async def _run() -> None:
            with tempfile.TemporaryDirectory() as tmp:
                tmp_path = Path(tmp)
                # 1) Anamorphic video: coded 320x360 with SAR 2:1 -> true display size 640x360 (16:9)
                anamorphic = tmp_path / "anamorphic.mp4"
                subprocess.run(
                    [
                        "ffmpeg", "-y",
                        "-f", "lavfi", "-i", "testsrc=duration=1.0:size=320x360:rate=24",
                        "-vf", "setsar=2/1",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        str(anamorphic),
                    ],
                    check=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )
                # 2) Video with black opening (0..1.0s) followed by sharp colorful testsrc (1.0..3.0s)
                fade_clip = tmp_path / "black_intro.mp4"
                subprocess.run(
                    [
                        "ffmpeg", "-y",
                        "-f", "lavfi", "-i", "color=c=black:s=640x360:d=1.0:r=24",
                        "-f", "lavfi", "-i", "testsrc2=duration=2.0:size=640x360:rate=24",
                        "-filter_complex", "[0:v][1:v]concat=n=2:v=1:a=0[v]",
                        "-map", "[v]",
                        "-c:v", "libx264", "-pix_fmt", "yuv420p",
                        str(fade_clip),
                    ],
                    check=True,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                )

                cfg = Settings(
                    workspace_dir=tmp_path / "ws",
                    db_path=tmp_path / "ws" / "video.db",
                    release_dir=tmp_path / "rel",
                    allowed_local_roots=[tmp_path],
                )
                app = AppContext.create(cfg)
                try:
                    out_sar = tmp_path / "sar_thumb.jpg"
                    await app.pipeline.generate_thumbnail(anamorphic, out_sar, timestamp_sec=0.4)
                    with Image.open(out_sar) as im:
                        # Must be normalized to 640x360 (16:9), not stretched 320x360
                        self.assertEqual(im.size, (640, 360))
                        self.assertEqual(im.format, "JPEG")

                    out_best = tmp_path / "best_thumb.jpg"
                    await app.pipeline.generate_thumbnail(fade_clip, out_best, timestamp_sec=None)
                    with Image.open(out_best) as im:
                        self.assertEqual(im.size, (640, 360))
                        mean_luma = ImageStat.Stat(im.convert("L")).mean[0]
                        # Must have skipped the black intro and picked a bright detailed frame
                        self.assertGreater(mean_luma, 35.0)
                finally:
                    app.close()

        asyncio.run(_run())

    def test_dashboard_thumbnail_css_prevents_flexbox_stretching(self) -> None:
        from video_mcp.dashboard.ui import DASHBOARD_HTML

        self.assertIn(".thumbs { display: flex;", DASHBOARD_HTML)
        self.assertIn("align-items: flex-start;", DASHBOARD_HTML)
        self.assertIn("object-fit: contain;", DASHBOARD_HTML)
        self.assertIn("width: auto; height: auto;", DASHBOARD_HTML)


if __name__ == "__main__":
    unittest.main()
