"""Composable FFmpeg video editing & dual-rendition export pipeline."""

from __future__ import annotations

import asyncio
import json
import re
import shutil
import subprocess
import uuid
from collections.abc import Callable
from pathlib import Path
from typing import Any

from video_mcp.media.face_tracker import SubjectFocus, estimate_subject_focus
from video_mcp.media.ffmpeg_runner import FFmpegRunner, sha256_file
from video_mcp.media.job_control import JobControlHandle
from video_mcp.media.social_kit import generate_social_kit
from video_mcp.media.transcriber import Transcriber, generate_karaoke_ass, generate_srt
from video_mcp.media.translator import translate_segments, translate_text
from video_mcp.media.voice_cloner import VoiceCloner
from video_mcp.models import (
    AudioNormalizeOp,
    AutoCaptionOp,
    BackgroundMusicOp,
    BurnSubtitlesOp,
    ColorPresetOp,
    CrossfadeMergeOp,
    EditOperation,
    FadeOp,
    OutputProfile,
    ReframeOp,
    RemoveSilencesOp,
    RenderedArtifact,
    ScaleOp,
    SmartCropOp,
    SourceAsset,
    SpeedOp,
    TextOverlayOp,
    TranscriptSegment,
    TrimOp,
    VoiceCloneOp,
    WatermarkOp,
)

ASPECT_DIMENSIONS: dict[str, tuple[int, int]] = {
    "16:9": (1920, 1080),
    "9:16": (1080, 1920),
    "1:1": (1080, 1080),
    "4:5": (1080, 1350),
}


def _escape_drawtext(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("%", "\\%")
    )


def _escape_filter_path(path: Path) -> str:
    """Escape a filesystem path for FFmpeg's `subtitles=` filtergraph option."""
    return (
        str(path)
        .replace("\\", "/")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("[", "\\[")
        .replace("]", "\\]")
    )


_SRT_TS_RE = re.compile(
    r"(\d{2}):(\d{2}):(\d{2}),(\d{3})\s*-->\s*(\d{2}):(\d{2}):(\d{2}),(\d{3})"
)


def _parse_srt_cues(srt_text: str) -> list[tuple[float, float, str]]:
    """Parse UTF-8 SRT text into `(start_sec, end_sec, text)` tuples."""
    cues: list[tuple[float, float, str]] = []
    for block in re.split(r"\r?\n\s*\r?\n", srt_text.strip()):
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) < 2:
            continue
        ts_line = lines[1] if _SRT_TS_RE.search(lines[1]) else lines[0]
        match = _SRT_TS_RE.search(ts_line)
        if not match:
            continue
        h1, m1, s1, ms1, h2, m2, s2, ms2 = (int(x) for x in match.groups())
        start = h1 * 3600 + m1 * 60 + s1 + ms1 / 1000.0
        end = h2 * 3600 + m2 * 60 + s2 + ms2 / 1000.0
        text_lines = lines[2:] if ts_line == lines[1] else lines[1:]
        text = " ".join(text_lines).strip()
        if text:
            cues.append((start, max(end, start + 0.1), text))
    return cues


_ASS_COLORS = {
    "white": "&H00FFFFFF",
    "yellow": "&H0000FFFF",
    "cyan": "&H00FFFF00",
    "lime": "&H0000FF00",
    "gold": "&H0000D7FF",
}


def _subtitle_force_style(
    font_size: int = 20,
    margin_v: int = 55,
    font_color: str = "white",
    highlight_bg: bool = True,
    position: str = "bottom",
) -> str:
    """Return ASS force_style string legible across both 16:9 and 9:16 exports."""
    primary = _ASS_COLORS.get(font_color.lower(), "&H00FFFFFF")
    align = {"bottom": 2, "center": 5, "top": 8}.get(position, 2)
    border_style = 4 if highlight_bg else 1
    return (
        f"FontName=Arial,FontSize={font_size},Bold=1,"
        f"PrimaryColour={primary},OutlineColour=&H00000000,BackColour=&H99000000,"
        f"BorderStyle={border_style},Outline=2,Shadow=1,MarginV={margin_v},Alignment={align}"
    )


def _atempo_chain(factor: float) -> list[str]:
    """Build chained atempo filters because FFmpeg atempo accepts [0.5, 2.0] per stage."""
    filters: list[str] = []
    remaining = factor
    while remaining > 2.0:
        filters.append("atempo=2.0")
        remaining /= 2.0
    while remaining < 0.5:
        filters.append("atempo=0.5")
        remaining /= 0.5
    filters.append(f"atempo={remaining:.4f}")
    return filters


def _render_text_overlay_png(
    text: str, font_size: int, font_color: str, out_path: Path
) -> Path | None:
    """Render a transparent PNG text banner using Pillow when FFmpeg lacks `drawtext`."""
    try:
        from PIL import Image, ImageDraw, ImageFont  # type: ignore[import-not-found]
    except ImportError:
        return None

    font: Any = None
    for candidate in (
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ):
        if Path(candidate).is_file():
            try:
                font = ImageFont.truetype(candidate, size=max(16, int(font_size)))
                break
            except Exception:
                pass
    if font is None:
        font = ImageFont.load_default()

    dummy = Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    draw = ImageDraw.Draw(dummy)
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = max(1, bbox[2] - bbox[0])
    th = max(1, bbox[3] - bbox[1])
    pad_x, pad_y = 22, 14
    w, h = tw + pad_x * 2, th + pad_y * 2

    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([(0, 0), (w - 1, h - 1)], radius=12, fill=(0, 0, 0, 150))
    try:
        d.text((pad_x - bbox[0], pad_y - bbox[1]), text, font=font, fill=font_color)
    except Exception:
        d.text((pad_x - bbox[0], pad_y - bbox[1]), text, font=font, fill="white")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(str(out_path), format="PNG")
    return out_path


def _reframe_filter(
    width: int,
    height: int,
    mode: str = "crop",
    focus_x: float = 0.5,
    focus_y: float = 0.5,
) -> str:
    if mode == "pad":
        return (
            f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,setsar=1"
        )
    clamped_x = min(1.0, max(0.0, focus_x))
    clamped_y = min(1.0, max(0.0, focus_y))
    x_expr = f"max(0,min(iw-{width},iw*{clamped_x:.4f}-{width / 2:.1f}))"
    y_expr = f"max(0,min(ih-{height},ih*{clamped_y:.4f}-{height / 2:.1f}))"
    return (
        f"scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height}:'{x_expr}':'{y_expr}',setsar=1"
    )


def _vertical_layout_filter_complex(
    width: int,
    height: int,
    layout: str,
    focus_x: float = 0.5,
    focus_y: float = 0.45,
) -> str:
    """Return FFmpeg filter_complex string for `blur_bg`, `smart_body`, or `split_screen` layouts."""
    if layout in ("blur_bg", "smart_body"):
        # Keeps the entire person/body & wide scene cleanly visible over a matching blurred 9:16 fill
        clamped_x = min(1.0, max(0.0, focus_x))
        bg_x = f"max(0,min(iw-{width},iw*{clamped_x:.4f}-{width / 2:.1f}))"
        return (
            "[0:v]split=2[bg][fg];"
            f"[bg]scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height}:'{bg_x}':(ih-{height})/2,gblur=sigma=28,setsar=1[bgblur];"
            f"[fg]scale={width}:{height}:force_original_aspect_ratio=decrease,setsar=1[fgsc];"
            "[bgblur][fgsc]overlay=(W-w)/2:(H-h)/2,setsar=1[vout]"
        )
    # split_screen: top half = wide gameplay center, bottom half = zoomed face/body crop
    half_h = height // 2
    clamped_x = min(1.0, max(0.0, focus_x))
    clamped_y = min(1.0, max(0.0, focus_y))
    x_expr = f"max(0,min(iw-{width},iw*{clamped_x:.4f}-{width / 2:.1f}))"
    y_expr = f"max(0,min(ih-{half_h},ih*{clamped_y:.4f}-{half_h / 2:.1f}))"
    return (
        "[0:v]split=2[top][bot];"
        f"[top]scale={width}:{half_h}:force_original_aspect_ratio=increase,"
        f"crop={width}:{half_h}:(iw-{width})/2:(ih-{half_h})/2,setsar=1[t];"
        f"[bot]scale={width}:{half_h}:force_original_aspect_ratio=increase,"
        f"crop={width}:{half_h}:'{x_expr}':'{y_expr}',setsar=1[b];"
        "[t][b]vstack=inputs=2,setsar=1[vout]"
    )


class VideoPipeline:
    """Executes edit operations, renders 16:9 / 9:16 / both outputs, thumbnails, and manifests."""

    def __init__(
        self,
        runner: FFmpegRunner,
        workspace_dir: Path,
        transcriber: Transcriber | None = None,
        voice_cloner: VoiceCloner | None = None,
        default_max_words_per_line: int = 6,
    ) -> None:
        self.runner = runner
        self.workspace_dir = workspace_dir
        self.transcriber = transcriber
        self.voice_cloner = voice_cloner
        self.default_max_words_per_line = default_max_words_per_line

    async def render_job(
        self,
        job_id: str,
        sources: list[SourceAsset],
        operations: list[EditOperation],
        output_profile: OutputProfile,
        watermark_sources: dict[str, SourceAsset] | None = None,
        voice_reference_sources: dict[str, SourceAsset] | None = None,
        bgm_sources: dict[str, SourceAsset] | None = None,
        job_title: str = "Studio Video",
        progress_cb: Callable[[float, str], None] | None = None,
        control: JobControlHandle | None = None,
    ) -> list[RenderedArtifact]:
        """Run the full editing pipeline for a job and return rendered media + metadata artifacts."""
        if not sources:
            raise ValueError("At least one source asset is required to render a job.")

        def _report(pct: float, stage: str) -> None:
            if progress_cb is not None:
                progress_cb(min(100.0, max(0.0, pct)), stage)

        async def _checkpoint() -> None:
            if control is not None:
                await control.checkpoint()

        def _sub_progress(start_pct: float, end_pct: float, stage: str) -> Callable[[float], None]:
            span = end_pct - start_pct
            return lambda frac: _report(start_pct + span * frac, stage)

        job_dir = self.workspace_dir / "renders" / job_id
        job_dir.mkdir(parents=True, exist_ok=True)
        thumb_dir = self.workspace_dir / "thumbnails" / job_id
        thumb_dir.mkdir(parents=True, exist_ok=True)

        caption_ops = [op for op in operations if isinstance(op, AutoCaptionOp)]
        voice_ops = [op for op in operations if isinstance(op, VoiceCloneOp)]
        silence_ops = [op for op in operations if isinstance(op, RemoveSilencesOp)]
        smart_crop_ops = [op for op in operations if isinstance(op, SmartCropOp)]
        bgm_ops = [op for op in operations if isinstance(op, BackgroundMusicOp)]
        crossfade_ops = [op for op in operations if isinstance(op, CrossfadeMergeOp)]
        pre_caption_ops = [
            op
            for op in operations
            if not isinstance(
                op,
                (
                    AutoCaptionOp,
                    VoiceCloneOp,
                    RemoveSilencesOp,
                    SmartCropOp,
                    BackgroundMusicOp,
                    CrossfadeMergeOp,
                ),
            )
        ]

        _report(2.0, "Preparing source")
        # Step 1: Prepare base input (single clip or concatenated multi-clip)
        if len(sources) == 1:
            base_input = Path(sources[0].local_path)
            has_audio = bool(sources[0].probe.get("has_audio", False))
            base_duration = float(sources[0].probe.get("duration_sec") or 0.0)
        else:
            base_input = job_dir / "concat_base.mp4"
            _report(5.0, "Concatenating clips")
            xfade_sec = crossfade_ops[-1].transition_sec if crossfade_ops else 0.0
            has_audio = await self._concat_sources(sources, base_input, transition_sec=xfade_sec)
            base_duration = sum(float(s.probe.get("duration_sec") or 0.0) for s in sources)

        # Step 2: Separate voice_clone and auto_caption from pre-caption edit ops
        # so trim/concat/speed run first, then transcription, AI voice replacement,
        # and SRT generation run on the cut clip (timestamps at 00:00:00,000) before
        # splitting into 16:9 and 9:16.
        artifacts: list[RenderedArtifact] = []

        if pre_caption_ops:
            await _checkpoint()
            pre_caption_path = job_dir / (
                "pre_caption.mp4"
                if (caption_ops or voice_ops or silence_ops)
                else "master_edited.mp4"
            )
            _report(5.0, "Applying edits")
            await self._apply_operations(
                input_path=base_input,
                output_path=pre_caption_path,
                operations=pre_caption_ops,
                has_audio=has_audio,
                watermark_sources=watermark_sources or {},
                progress_cb=_sub_progress(5.0, 15.0, "Applying edits"),
                duration_sec=base_duration or None,
            )
        else:
            pre_caption_path = base_input

        if silence_ops and has_audio:
            await _checkpoint()
            _report(15.0, "Removing silent gaps")
            s_op = silence_ops[-1]
            sil_out = job_dir / (
                "pre_caption_nosilence.mp4" if (caption_ops or voice_ops) else "master_edited.mp4"
            )
            pre_caption_path = await self._remove_silences(
                input_path=pre_caption_path,
                output_path=sil_out,
                noise_db=s_op.noise_db,
                min_silence_sec=s_op.min_silence_sec,
                padding_sec=s_op.padding_sec,
                has_audio=has_audio,
                control=control,
            )

        cached_segments: list[TranscriptSegment] | None = None
        if caption_ops or (voice_ops and not voice_ops[-1].script_text):
            await _checkpoint()
            if not has_audio:
                cached_segments = []
            else:
                if self.transcriber is None:
                    raise RuntimeError("Transcription requested but Transcriber is not configured.")
                _report(16.0, "Transcribing audio (Whisper)")
                cached_segments = await self.transcriber.transcribe_media(
                    pre_caption_path, word_timestamps=True
                )

        voiced_path = pre_caption_path
        if voice_ops:
            await _checkpoint()
            if self.voice_cloner is None:
                raise RuntimeError("VoiceCloneOp requested but VoiceCloner is not configured.")
            v_op = voice_ops[-1]
            script_text = (v_op.script_text or "").strip()
            if not script_text and cached_segments:
                script_text = " ".join(s.text.strip() for s in cached_segments if s.text.strip())
            if not script_text:
                raise RuntimeError("VoiceCloneOp found no spoken text or script_text to synthesize.")

            ref_audio_path: Path | None = None
            if v_op.reference_audio_source_id:
                ref_src = (voice_reference_sources or {}).get(v_op.reference_audio_source_id)
                if ref_src is None:
                    raise ValueError(
                        f"Voice reference source not found: {v_op.reference_audio_source_id}"
                    )
                ref_audio_path = Path(ref_src.local_path)
            elif self.voice_cloner.settings.voice_provider in {"coqui", "omnivoice"} and has_audio:
                ref_start = float(cached_segments[0].start) if cached_segments else 0.0
                ref_audio_path = await self.voice_cloner.extract_reference_sample(
                    pre_caption_path,
                    job_dir / "voice_reference.wav",
                    start_sec=max(0.0, ref_start),
                )

            _report(30.0, "Cloning AI voice")
            dub_lang = (v_op.target_language or v_op.language).strip()
            if v_op.target_language:
                _report(34.0, f"Translating to {dub_lang}")
                # Use auto-detection when source & target share default 'en' (e.g. non-English video dubbed to English)
                src_lang = (
                    "auto"
                    if v_op.language.strip().lower() == dub_lang.lower()
                    else v_op.language
                )
                if cached_segments:
                    cached_segments = await translate_segments(
                        cached_segments, target_language=dub_lang, source_language=src_lang
                    )
                if v_op.script_text and v_op.script_text.strip():
                    script_text = await translate_text(
                        script_text, target_language=dub_lang, source_language=src_lang
                    )
                elif cached_segments:
                    script_text = " ".join(
                        s.text.strip() for s in cached_segments if s.text.strip()
                    )

            dub_wav = job_dir / "ai_voice_dub.wav"
            pre_probe = await self.runner.probe(pre_caption_path)
            video_dur = float(pre_probe.get("duration_sec") or 0.0)

            if not (v_op.script_text and v_op.script_text.strip()) and cached_segments:
                turns = self._group_dub_turns(cached_segments)
                if len(turns) == 1 and turns[0][0] <= 0.25:
                    await self.voice_cloner.synthesize(
                        text=turns[0][2],
                        output_path=dub_wav,
                        reference_audio_path=ref_audio_path,
                        voice_id=v_op.voice_id,
                        language=dub_lang,
                    )
                elif turns:
                    import tempfile

                    with tempfile.TemporaryDirectory(prefix="dub_turns_") as tmp_dir:
                        tmp_root = Path(tmp_dir)
                        turns_with_wavs: list[tuple[float, float, Path]] = []
                        total_turns = len(turns)
                        for idx, (t_start, t_end, t_text) in enumerate(turns):
                            await _checkpoint()
                            pct = 36.0 + (20.0 * idx / max(total_turns, 1))
                            _report(
                                pct,
                                f"Dubbing segment {idx + 1}/{total_turns} ({dub_lang})",
                            )
                            seg_wav = tmp_root / f"turn_{idx:04d}.wav"
                            await self.voice_cloner.synthesize(
                                text=t_text,
                                output_path=seg_wav,
                                reference_audio_path=ref_audio_path,
                                voice_id=v_op.voice_id,
                                language=dub_lang,
                            )
                            turns_with_wavs.append((t_start, t_end, seg_wav))
                        await self._assemble_synced_dub_wav(
                            turns_with_wavs=turns_with_wavs,
                            output_wav=dub_wav,
                            total_duration_sec=max(video_dur, turns[-1][1]),
                        )
                else:
                    await self.voice_cloner.synthesize(
                        text=script_text,
                        output_path=dub_wav,
                        reference_audio_path=ref_audio_path,
                        voice_id=v_op.voice_id,
                        language=dub_lang,
                    )
            else:
                await self.voice_cloner.synthesize(
                    text=script_text,
                    output_path=dub_wav,
                    reference_audio_path=ref_audio_path,
                    voice_id=v_op.voice_id,
                    language=dub_lang,
                )
            artifacts.append(
                self._make_artifact(
                    kind="voice_dub",
                    path=dub_wav,
                    mime_type="audio/wav",
                    metadata={
                        "provider": self.voice_cloner.settings.voice_provider,
                        "language": dub_lang,
                    },
                )
            )

            voiced_path = job_dir / ("pre_caption_voiced.mp4" if caption_ops else "master_edited.mp4")
            _report(58.0, "Replacing audio with AI voice")
            await self._apply_voice_dub(
                input_path=pre_caption_path,
                output_path=voiced_path,
                dub_audio_path=dub_wav,
                keep_background_audio=v_op.keep_background_audio,
                has_audio=has_audio,
            )
            has_audio = True

        if caption_ops and cached_segments:
            cap_op = caption_ops[-1]
            _report(60.0, "Generating captions")
            transcript_path = job_dir / "transcript.json"
            transcript_path.write_text(
                json.dumps([s.model_dump() for s in cached_segments], indent=2),
                encoding="utf-8",
            )
            artifacts.append(
                self._make_artifact(
                    kind="transcript",
                    path=transcript_path,
                    mime_type="application/json",
                    metadata={"segment_count": len(cached_segments)},
                )
            )

            srt_path = job_dir / "captions.srt"
            generate_srt(
                segments=cached_segments,
                output_srt_path=srt_path,
                max_words_per_cue=cap_op.max_words_per_cue or self.default_max_words_per_line,
                max_chars_per_cue=cap_op.max_chars_per_cue,
            )
            artifacts.append(
                self._make_artifact(
                    kind="subtitles_srt",
                    path=srt_path,
                    mime_type="application/x-subrip",
                    metadata={"segment_count": len(cached_segments)},
                )
            )

            ass_path: Path | None = None
            if cap_op.word_highlight:
                ass_path = job_dir / "captions.ass"
                generate_karaoke_ass(
                    segments=cached_segments,
                    output_ass_path=ass_path,
                    max_words_per_cue=cap_op.max_words_per_cue or self.default_max_words_per_line,
                    max_chars_per_cue=cap_op.max_chars_per_cue,
                    font_size=cap_op.font_size,
                    margin_v=cap_op.margin_v,
                    font_color=cap_op.font_color,
                    highlight_color=cap_op.highlight_color,
                    highlight_bg=cap_op.highlight_bg,
                    position=cap_op.position,
                )

            master_path = job_dir / "master_edited.mp4"
            pre_probe = await self.runner.probe(voiced_path)
            pre_dur = float(pre_probe.get("duration_sec") or base_duration or 0.0)
            _report(62.0, "Burning captions")
            await self._burn_subtitles_only(
                input_path=voiced_path,
                output_path=master_path,
                srt_path=srt_path,
                has_audio=bool(pre_probe.get("has_audio", has_audio)),
                font_size=cap_op.font_size,
                margin_v=cap_op.margin_v,
                font_color=cap_op.font_color,
                highlight_bg=cap_op.highlight_bg,
                position=cap_op.position,
                ass_path=ass_path,
                progress_cb=_sub_progress(62.0, 75.0, "Burning captions"),
                duration_sec=pre_dur or None,
            )
        else:
            master_path = voiced_path

        if bgm_ops:
            await _checkpoint()
            bgm_op = bgm_ops[-1]
            bgm_src = (bgm_sources or {}).get(bgm_op.audio_source_id)
            if bgm_src is None:
                raise ValueError(f"Background music source not found: {bgm_op.audio_source_id}")
            bgm_out = job_dir / "master_bgm.mp4"
            _report(74.0, "Mixing background music")
            cur_probe = await self.runner.probe(master_path)
            await self._mix_background_music(
                input_path=master_path,
                bgm_path=Path(bgm_src.local_path),
                output_path=bgm_out,
                has_audio=bool(cur_probe.get("has_audio", has_audio)),
                music_volume=bgm_op.music_volume,
                ducking=bgm_op.ducking,
            )
            master_path = bgm_out
            has_audio = True

        master_probe = await self.runner.probe(master_path)
        master_dur = float(master_probe.get("duration_sec") or base_duration or 0.0)

        # Step 3: Export requested output profile(s)
        targets: list[tuple[str, str, int, int]] = []
        if output_profile in (OutputProfile.LANDSCAPE_16X9, OutputProfile.BOTH):
            targets.append(("video_16x9", "landscape_16x9.mp4", 1920, 1080))
        if output_profile in (OutputProfile.VERTICAL_9X16, OutputProfile.BOTH):
            targets.append(("video_9x16", "vertical_9x16.mp4", 1080, 1920))

        rendition_probes: dict[str, Any] = {"master": master_probe, "renditions": {}}
        export_start = 75.0 if (pre_caption_ops or caption_ops or voice_ops) else 10.0
        export_end = 97.0
        step_span = (export_end - export_start) / max(1, len(targets))

        use_smart_crop = any(op.enabled for op in smart_crop_ops)
        vertical_layout = smart_crop_ops[-1].layout if smart_crop_ops else "crop"
        subject = SubjectFocus()
        if use_smart_crop and any(k == "video_9x16" for k, *_ in targets):
            _report(74.0, "Tracking face & full body for 9:16")
            subject = await estimate_subject_focus(master_path)

        for idx, (kind, filename, w, h) in enumerate(targets):
            await _checkpoint()
            stage_label = f"Exporting {w}x{h}"
            s_pct = export_start + idx * step_span
            e_pct = s_pct + step_span
            _report(s_pct, stage_label)
            out_path = job_dir / filename
            focus_x = subject.focus_x if kind == "video_9x16" else 0.5
            focus_y = subject.focus_y if kind == "video_9x16" else 0.5
            layout = vertical_layout if kind == "video_9x16" else "crop"
            if kind == "video_9x16" and layout == "crop" and subject.far_or_wide:
                layout = "smart_body"
            await self._export_rendition(
                master_path,
                out_path,
                w,
                h,
                master_probe["has_audio"],
                focus_x=focus_x,
                focus_y=focus_y,
                layout=layout,
                progress_cb=_sub_progress(s_pct, e_pct, stage_label),
                duration_sec=master_dur or None,
            )
            probe_data = await self.runner.probe(out_path)
            rendition_probes["renditions"][kind] = probe_data
            artifacts.append(
                self._make_artifact(
                    kind=kind,  # type: ignore[arg-type]
                    path=out_path,
                    mime_type="video/mp4",
                    metadata={"width": w, "height": h, "probe": probe_data},
                )
            )

            # Generate a high-quality, aspect-ratio-true review thumbnail for each rendered format
            thumb_path = thumb_dir / f"{kind}_thumb.jpg"
            await self.generate_thumbnail(out_path, thumb_path, timestamp_sec=None)
            thumb_w, thumb_h = w, h
            try:
                from PIL import Image

                with Image.open(thumb_path) as _tim:
                    thumb_w, thumb_h = _tim.size
            except Exception:
                pass
            artifacts.append(
                self._make_artifact(
                    kind="thumbnail",
                    path=thumb_path,
                    mime_type="image/jpeg",
                    metadata={"for_rendition": kind, "width": thumb_w, "height": thumb_h},
                )
            )

        _report(98.0, "Writing metadata manifest")

        # Step 4: Write structured probe & manifest JSON artifacts
        probe_json_path = job_dir / "probe.json"
        probe_json_path.write_text(json.dumps(rendition_probes, indent=2), encoding="utf-8")
        artifacts.append(
            self._make_artifact(
                kind="probe",
                path=probe_json_path,
                mime_type="application/json",
                metadata={"renditions": list(rendition_probes["renditions"].keys())},
            )
        )

        if cached_segments or any(
            isinstance(
                op,
                (
                    AutoCaptionOp,
                    VoiceCloneOp,
                    RemoveSilencesOp,
                    SmartCropOp,
                    BackgroundMusicOp,
                    ColorPresetOp,
                    CrossfadeMergeOp,
                ),
            )
            for op in operations
        ):
            social_kit = generate_social_kit(cached_segments, job_title)
            social_kit_path = job_dir / "social_kit.json"
            social_kit_path.write_text(json.dumps(social_kit, indent=2), encoding="utf-8")
            artifacts.append(
                self._make_artifact(
                    kind="social_kit",
                    path=social_kit_path,
                    mime_type="application/json",
                    metadata=social_kit,
                )
            )

        manifest = {
            "job_id": job_id,
            "output_profile": output_profile.value,
            "source_ids": [s.source_id for s in sources],
            "operations": [op.model_dump() for op in operations],
            "artifacts": [a.model_dump() for a in artifacts],
        }
        manifest_path = job_dir / "manifest.json"
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        artifacts.append(
            self._make_artifact(
                kind="manifest",
                path=manifest_path,
                mime_type="application/json",
                metadata={"artifact_count": len(artifacts) + 1},
            )
        )
        return artifacts

    @staticmethod
    def _score_thumbnail_frame(image_path: Path) -> float:
        """Score a candidate frame by sharpness, contrast, exposure, and color richness."""
        from PIL import Image, ImageFilter, ImageStat

        with Image.open(image_path) as raw:
            img = raw.convert("RGB")
            img.thumbnail((320, 320))
            gray = img.convert("L")
            gray_stat = ImageStat.Stat(gray)
            mean_luma = float(gray_stat.mean[0])
            std_luma = float(gray_stat.stddev[0])

            # Strongly penalize near-black fade-ins and blown-out white frames
            exposure_gate = 0.12 if (mean_luma < 18.0 or mean_luma > 240.0) else 1.0
            exposure_score = max(0.0, 1.0 - abs(mean_luma - 128.0) / 140.0)
            contrast_score = min(std_luma, 75.0) / 75.0

            edges = gray.filter(ImageFilter.FIND_EDGES)
            edge_std = float(ImageStat.Stat(edges).stddev[0])
            sharpness_score = min(edge_std, 60.0) / 60.0

            sat_channel = img.convert("HSV").split()[1]
            sat_mean = float(ImageStat.Stat(sat_channel).mean[0])
            color_score = min(sat_mean, 120.0) / 120.0

            return (
                sharpness_score * 0.55
                + contrast_score * 0.25
                + color_score * 0.12
                + exposure_score * 0.08
            ) * exposure_gate

    @staticmethod
    def _save_crisp_jpeg(source_png: Path, output_path: Path) -> None:
        """Encode a lossless PNG frame into a crisp 4:4:4 JPEG without altering aspect ratio."""
        from PIL import Image, ImageFilter

        with Image.open(source_png) as raw:
            rgb = raw.convert("RGB")
            # Gentle unsharp mask preserves fine detail without halos or artifacts
            crisp = rgb.filter(ImageFilter.UnsharpMask(radius=1.0, percent=40, threshold=3))
            crisp.save(
                output_path,
                format="JPEG",
                quality=95,
                subsampling=0,
                optimize=True,
            )

    async def generate_thumbnail(
        self,
        video_path: Path,
        output_path: Path,
        timestamp_sec: float | None = 0.5,
    ) -> Path:
        """Extract a crisp, aspect-ratio-true JPEG thumbnail.

        - Normalizes non-square pixel aspect ratios (`SAR != 1:1`) via Lanczos scaling
          so thumbnails are never stretched.
        - When `timestamp_sec` is `None`, samples multiple candidate frames across the
          video and picks the sharpest, best-exposed frame (avoiding black fade-ins).
        - Encodes via lossless PNG -> Pillow JPEG (quality=95, 4:4:4 subsampling=0)
          for sharp detail without FFmpeg MJPEG blockiness.
        """
        import tempfile

        output_path.parent.mkdir(parents=True, exist_ok=True)
        probe = await self.runner.probe(video_path)
        duration = float(probe.get("duration_sec") or 1.0)
        max_ts = max(0.0, duration - 0.05)

        if timestamp_sec is not None:
            candidate_times = [min(max(0.0, float(timestamp_sec)), max_ts)]
        elif duration <= 0.6:
            candidate_times = [min(duration * 0.5, max_ts)]
        elif duration <= 2.5:
            candidate_times = [min(duration * frac, max_ts) for frac in (0.20, 0.50, 0.80)]
        else:
            candidate_times = [
                min(duration * frac, max_ts) for frac in (0.15, 0.32, 0.50, 0.68, 0.82)
            ]

        # Normalize pixel aspect ratio (SAR -> 1:1) with Lanczos so display aspect ratio is exact
        vf_sar = "scale=trunc(iw*sar/2)*2:trunc(ih/2)*2:flags=lanczos,setsar=1"

        try:
            with tempfile.TemporaryDirectory(prefix="thumb_") as tmp_dir:
                tmp_root = Path(tmp_dir)
                extracted: list[Path] = []
                for idx, ts in enumerate(candidate_times):
                    png_path = tmp_root / f"cand_{idx}.png"
                    args = [
                        "-ss",
                        f"{ts:.3f}",
                        "-i",
                        str(video_path),
                        "-frames:v",
                        "1",
                        "-vf",
                        vf_sar,
                        "-vcodec",
                        "png",
                        str(png_path),
                    ]
                    try:
                        await self.runner.run_ffmpeg(args)
                        if png_path.is_file() and png_path.stat().st_size > 0:
                            extracted.append(png_path)
                    except Exception:
                        continue

                if not extracted:
                    # Fallback to frame 0 if seeking failed
                    png_path = tmp_root / "fallback.png"
                    await self.runner.run_ffmpeg(
                        [
                            "-i",
                            str(video_path),
                            "-frames:v",
                            "1",
                            "-vf",
                            vf_sar,
                            "-vcodec",
                            "png",
                            str(png_path),
                        ]
                    )
                    if png_path.is_file() and png_path.stat().st_size > 0:
                        extracted.append(png_path)

                if extracted:
                    best_png = (
                        extracted[0]
                        if len(extracted) == 1
                        else await asyncio.to_thread(
                            max, extracted, key=self._score_thumbnail_frame
                        )
                    )
                    await asyncio.to_thread(self._save_crisp_jpeg, best_png, output_path)
                    return output_path
        except Exception:
            pass

        # Safe direct FFmpeg fallback if Pillow is unavailable
        ts = candidate_times[0]
        await self.runner.run_ffmpeg(
            [
                "-ss",
                f"{ts:.3f}",
                "-i",
                str(video_path),
                "-frames:v",
                "1",
                "-vf",
                vf_sar,
                "-q:v",
                "1",
                "-qmin",
                "1",
                str(output_path),
            ]
        )
        return output_path

    async def _concat_sources(
        self,
        sources: list[SourceAsset],
        output_path: Path,
        transition_sec: float = 0.0,
    ) -> bool:
        """Normalize and concatenate multiple clips, optionally with crossfades."""
        any_audio = any(bool(s.probe.get("has_audio", False)) for s in sources)
        inputs: list[str] = []
        filter_parts: list[str] = []
        concat_inputs: list[str] = []

        # Use first video's resolution or 1920x1080 as common concat canvas
        first_v = sources[0].probe.get("video") or {}
        target_w = int(first_v.get("width") or 1920)
        target_h = int(first_v.get("height") or 1080)
        durations = [float(s.probe.get("duration_sec") or 0.0) for s in sources]
        use_xfade = (
            transition_sec > 0.0
            and len(sources) > 1
            and all(d >= transition_sec * 1.5 for d in durations)
        )

        for idx, src in enumerate(sources):
            inputs.extend(["-i", src.local_path])
            filter_parts.append(
                f"[{idx}:v]scale={target_w}:{target_h}:force_original_aspect_ratio=decrease,"
                f"pad={target_w}:{target_h}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps=30,format=yuv420p,settb=AVTB[v{idx}]"
            )
            if any_audio:
                if src.probe.get("has_audio"):
                    filter_parts.append(
                        f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo[a{idx}]"
                    )
                else:
                    dur = durations[idx] or 1.0
                    filter_parts.append(
                        f"anullsrc=channel_layout=stereo:sample_rate=48000:d={dur:.3f}[a{idx}]"
                    )
                concat_inputs.append(f"[v{idx}][a{idx}]")
            else:
                concat_inputs.append(f"[v{idx}]")

        if use_xfade:
            cur_v = "v0"
            cur_a = "a0"
            offset = durations[0] - transition_sec
            for idx in range(1, len(sources)):
                next_v = "vcat" if idx == len(sources) - 1 else f"vx{idx}"
                filter_parts.append(
                    f"[{cur_v}][v{idx}]xfade=transition=fade:duration={transition_sec:.3f}:offset={max(0.0, offset):.3f}[{next_v}]"
                )
                cur_v = next_v
                if any_audio:
                    next_a = "acat" if idx == len(sources) - 1 else f"ax{idx}"
                    filter_parts.append(
                        f"[{cur_a}][a{idx}]acrossfade=d={transition_sec:.3f}:c1=tri:c2=tri[{next_a}]"
                    )
                    cur_a = next_a
                offset += durations[idx] - transition_sec
        else:
            a_flag = 1 if any_audio else 0
            out_streams = "[vcat][acat]" if any_audio else "[vcat]"
            filter_parts.append(
                f"{''.join(concat_inputs)}concat=n={len(sources)}:v=1:a={a_flag}{out_streams}"
            )

        args = [
            *inputs,
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            "[vcat]",
            *(["-map", "[acat]", "-c:a", "aac", "-b:a", "192k"] if any_audio else []),
            *self.runner.video_encoder_args(preset="medium", crf=18),
            "-movflags",
            "+faststart",
            str(output_path),
        ]
        await self.runner.run_ffmpeg(args)
        return any_audio

    async def _apply_operations(
        self,
        input_path: Path,
        output_path: Path,
        operations: list[EditOperation],
        has_audio: bool,
        watermark_sources: dict[str, SourceAsset],
        progress_cb: Callable[[float], None] | None = None,
        duration_sec: float | None = None,
    ) -> None:
        """Compile EditOperation list into an FFmpeg filtergraph and render master_edited.mp4."""
        pre_trim: list[str] = []
        v_filters: list[str] = []
        a_filters: list[str] = []
        extra_inputs: list[str] = []
        overlay_ops: list[WatermarkOp] = []
        text_png_overlays: list[tuple[Path, TextOverlayOp]] = []

        for op in operations:
            if isinstance(op, TrimOp):
                pre_trim = ["-ss", f"{op.start_sec:.3f}"]
                if op.end_sec is not None:
                    pre_trim.extend(["-to", f"{op.end_sec:.3f}"])
                elif op.duration_sec is not None:
                    pre_trim.extend(["-t", f"{op.duration_sec:.3f}"])
            elif isinstance(op, ScaleOp):
                v_filters.append(f"scale={op.width}:{op.height}:flags=lanczos,setsar=1")
            elif isinstance(op, ReframeOp):
                w, h = ASPECT_DIMENSIONS[op.aspect_ratio]
                if op.width and op.height:
                    w, h = op.width, op.height
                v_filters.append(_reframe_filter(w, h, op.mode))
            elif isinstance(op, AudioNormalizeOp):
                if has_audio:
                    a_filters.append(
                        f"loudnorm=I={op.target_i}:TP={op.target_tp}:LRA={op.target_lra}"
                    )
            elif isinstance(op, FadeOp):
                if op.fade_in_sec > 0:
                    v_filters.append(f"fade=t=in:st=0:d={op.fade_in_sec:.3f}")
                    if has_audio:
                        a_filters.append(f"afade=t=in:st=0:d={op.fade_in_sec:.3f}")
                if op.fade_out_sec > 0 and op.total_duration_sec:
                    start_out = max(0.0, op.total_duration_sec - op.fade_out_sec)
                    v_filters.append(
                        f"fade=t=out:st={start_out:.3f}:d={op.fade_out_sec:.3f}"
                    )
                    if has_audio:
                        a_filters.append(
                            f"afade=t=out:st={start_out:.3f}:d={op.fade_out_sec:.3f}"
                        )
            elif isinstance(op, SpeedOp):
                if abs(op.factor - 1.0) > 1e-3:
                    v_filters.append(f"setpts=PTS/{op.factor:.4f}")
                    if has_audio:
                        a_filters.extend(_atempo_chain(op.factor))
            elif isinstance(op, TextOverlayOp):
                if self.runner.has_filter("drawtext"):
                    y_expr = {
                        "top": "40",
                        "center": "(h-text_h)/2",
                        "bottom": "h-text_h-48",
                    }[op.position]
                    draw = (
                        f"drawtext=text='{_escape_drawtext(op.text)}':"
                        f"fontsize={op.font_size}:fontcolor={op.font_color}:"
                        f"x=(w-text_w)/2:y={y_expr}:box=1:boxcolor=black@0.45:boxborderw=10"
                    )
                    if op.start_sec is not None and op.end_sec is not None:
                        draw += f":enable='between(t,{op.start_sec:.3f},{op.end_sec:.3f})'"
                    v_filters.append(draw)
                else:
                    png_path = _render_text_overlay_png(
                        op.text,
                        op.font_size,
                        op.font_color,
                        output_path.parent / f"text_overlay_{uuid.uuid4().hex[:8]}.png",
                    )
                    if png_path is not None:
                        text_png_overlays.append((png_path, op))
            elif isinstance(op, BurnSubtitlesOp):
                sub_path = Path(op.subtitle_path)
                if not sub_path.is_file():
                    raise FileNotFoundError(f"Subtitle file not found: {sub_path}")
                style = _subtitle_force_style()
                v_filters.append(
                    f"subtitles=filename='{_escape_filter_path(sub_path)}':force_style='{style}'"
                )
            elif isinstance(op, ColorPresetOp):
                preset_filters = {
                    "original": None,
                    "cinematic": "eq=contrast=1.12:saturation=0.88:brightness=-0.02,colorbalance=rs=-0.02:gs=0.0:bs=0.04",
                    "vivid": "eq=contrast=1.10:saturation=1.28:brightness=0.02",
                    "warm": "eq=saturation=1.10,colorbalance=rs=0.06:gs=0.02:bs=-0.06",
                    "bw": "hue=s=0,eq=contrast=1.15",
                }
                flt = preset_filters.get(op.preset)
                if flt:
                    v_filters.append(flt)
            elif isinstance(op, WatermarkOp):
                if op.image_source_id not in watermark_sources:
                    raise ValueError(f"Watermark source not found: {op.image_source_id}")
                overlay_ops.append(op)

        # Build command
        args: list[str] = [*pre_trim, "-i", str(input_path)]
        for wm in overlay_ops:
            extra_inputs.extend(["-i", watermark_sources[wm.image_source_id].local_path])
        for png_path, _txt_op in text_png_overlays:
            extra_inputs.extend(["-i", str(png_path)])
        args.extend(extra_inputs)

        if overlay_ops or text_png_overlays:
            # Use filter_complex when watermark or PNG text overlay inputs are present
            fc_parts: list[str] = []
            cur_v = "0:v"
            if v_filters:
                fc_parts.append(f"[{cur_v}]{','.join(v_filters)}[vbase]")
                cur_v = "vbase"
            input_idx = 1
            for wm in overlay_ops:
                pos_expr = {
                    "top-left": f"{wm.margin_px}:{wm.margin_px}",
                    "top-right": f"W-w-{wm.margin_px}:{wm.margin_px}",
                    "bottom-left": f"{wm.margin_px}:H-h-{wm.margin_px}",
                    "bottom-right": f"W-w-{wm.margin_px}:H-h-{wm.margin_px}",
                }[wm.position]
                fc_parts.append(
                    f"[{input_idx}:v]scale={wm.scale_width}:-1,format=rgba,"
                    f"colorchannelmixer=aa={wm.opacity:.2f}[wm{input_idx}]"
                )
                next_v = f"vout{input_idx}"
                fc_parts.append(f"[{cur_v}][wm{input_idx}]overlay={pos_expr}[{next_v}]")
                cur_v = next_v
                input_idx += 1

            for _png_path, txt_op in text_png_overlays:
                pos_expr = {
                    "top": "(W-w)/2:40",
                    "center": "(W-w)/2:(H-h)/2",
                    "bottom": "(W-w)/2:H-h-48",
                }[txt_op.position]
                enable_part = ""
                if txt_op.start_sec is not None and txt_op.end_sec is not None:
                    enable_part = f":enable='between(t,{txt_op.start_sec:.3f},{txt_op.end_sec:.3f})'"
                next_v = f"vout{input_idx}"
                fc_parts.append(
                    f"[{cur_v}][{input_idx}:v]overlay={pos_expr}{enable_part}[{next_v}]"
                )
                cur_v = next_v
                input_idx += 1

            map_args = ["-map", f"[{cur_v}]"]
            if has_audio:
                if a_filters:
                    fc_parts.append(f"[0:a]{','.join(a_filters)}[aout]")
                    map_args.extend(["-map", "[aout]"])
                else:
                    map_args.extend(["-map", "0:a?"])

            args.extend(["-filter_complex", ";".join(fc_parts), *map_args])
        else:
            if v_filters:
                args.extend(["-vf", ",".join(v_filters)])
            if has_audio and a_filters:
                args.extend(["-af", ",".join(a_filters)])

        args.extend(
            [
                *self.runner.video_encoder_args(preset="medium", crf=18),
                "-pix_fmt",
                "yuv420p",
                *(["-c:a", "aac", "-b:a", "192k"] if has_audio else ["-an"]),
                "-movflags",
                "+faststart",
                str(output_path),
            ]
        )
        await self.runner.run_ffmpeg(args, progress_cb=progress_cb, duration_sec=duration_sec)

    async def _mix_background_music(
        self,
        input_path: Path,
        bgm_path: Path,
        output_path: Path,
        has_audio: bool,
        music_volume: float = 0.22,
        ducking: bool = True,
    ) -> None:
        """Loop and mix background music into `input_path`, optionally ducking under speech."""
        if has_audio:
            if ducking:
                fc = (
                    f"[1:a]volume={music_volume:.3f}[bgm];"
                    "[0:a]asplit=2[voice][sc];"
                    "[bgm][sc]sidechaincompress=threshold=0.03:ratio=8:attack=15:release=250[ducked];"
                    "[voice][ducked]amix=inputs=2:duration=first:dropout_transition=2[aout]"
                )
            else:
                fc = (
                    f"[1:a]volume={music_volume:.3f}[bgm];"
                    "[0:a][bgm]amix=inputs=2:duration=first:dropout_transition=2[aout]"
                )
            args = [
                "-i",
                str(input_path),
                "-stream_loop",
                "-1",
                "-i",
                str(bgm_path),
                "-filter_complex",
                fc,
                "-map",
                "0:v",
                "-map",
                "[aout]",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-shortest",
                "-movflags",
                "+faststart",
                str(output_path),
            ]
        else:
            args = [
                "-i",
                str(input_path),
                "-stream_loop",
                "-1",
                "-i",
                str(bgm_path),
                "-filter_complex",
                f"[1:a]volume={music_volume:.3f}[aout]",
                "-map",
                "0:v",
                "-map",
                "[aout]",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-shortest",
                "-movflags",
                "+faststart",
                str(output_path),
            ]
        await self.runner.run_ffmpeg(args)

    async def _burn_subtitles_only(
        self,
        input_path: Path,
        output_path: Path,
        srt_path: Path,
        has_audio: bool,
        font_size: int = 20,
        margin_v: int = 55,
        font_color: str = "white",
        highlight_bg: bool = True,
        position: str = "bottom",
        ass_path: Path | None = None,
        progress_cb: Callable[[float], None] | None = None,
        duration_sec: float | None = None,
    ) -> None:
        if ass_path is not None and ass_path.is_file() and (
            self.runner.has_filter("ass") or self.runner.has_filter("subtitles")
        ):
            flt = "ass" if self.runner.has_filter("ass") else "subtitles"
            vf = f"{flt}=filename='{_escape_filter_path(ass_path)}'"
            args = [
                "-i",
                str(input_path),
                "-vf",
                vf,
                *self.runner.video_encoder_args(preset="medium", crf=18),
                "-pix_fmt",
                "yuv420p",
                *(["-c:a", "copy"] if has_audio else ["-an"]),
                "-movflags",
                "+faststart",
                str(output_path),
            ]
            await self.runner.run_ffmpeg(args, progress_cb=progress_cb, duration_sec=duration_sec)
            return

        if self.runner.has_filter("subtitles"):
            style = _subtitle_force_style(
                font_size=font_size,
                margin_v=margin_v,
                font_color=font_color,
                highlight_bg=highlight_bg,
                position=position,
            )
            vf = f"subtitles=filename='{_escape_filter_path(srt_path)}':force_style='{style}'"
            args = [
                "-i",
                str(input_path),
                "-vf",
                vf,
                *self.runner.video_encoder_args(preset="medium", crf=18),
                "-pix_fmt",
                "yuv420p",
                *(["-c:a", "copy"] if has_audio else ["-an"]),
                "-movflags",
                "+faststart",
                str(output_path),
            ]
            await self.runner.run_ffmpeg(args, progress_cb=progress_cb, duration_sec=duration_sec)
            return

        await self._burn_srt_with_pillow_overlay(
            input_path=input_path,
            output_path=output_path,
            srt_path=srt_path,
            has_audio=has_audio,
            margin_v=margin_v,
            progress_cb=progress_cb,
            duration_sec=duration_sec,
        )

    async def _burn_srt_with_pillow_overlay(
        self,
        input_path: Path,
        output_path: Path,
        srt_path: Path,
        has_audio: bool,
        margin_v: int = 55,
        progress_cb: Callable[[float], None] | None = None,
        duration_sec: float | None = None,
    ) -> None:
        """Render SRT cues as transparent PNGs with Pillow and overlay via FFmpeg."""
        cues = _parse_srt_cues(srt_path.read_text(encoding="utf-8"))
        if not cues:
            shutil.copy2(input_path, output_path)
            return

        from PIL import Image, ImageDraw, ImageFont

        probe = await self.runner.probe(input_path)
        video_info = probe.get("video") or {}
        vid_h = int(video_info.get("height") or 1080)
        vid_w = int(video_info.get("width") or 1920)
        px_size = max(20, int(vid_h * 0.045))

        font: Any = None
        for font_candidate in (
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ):
            if Path(font_candidate).is_file():
                try:
                    font = ImageFont.truetype(font_candidate, px_size)
                    break
                except Exception:
                    continue
        if font is None:
            font = ImageFont.load_default()

        cue_dir = output_path.parent / "caption_pngs"
        cue_dir.mkdir(parents=True, exist_ok=True)
        cue_pngs: list[tuple[float, float, Path]] = []

        for idx, (start, end, text) in enumerate(cues):
            dummy = Image.new("RGBA", (10, 10))
            d_draw = ImageDraw.Draw(dummy)
            bbox = d_draw.textbbox((0, 0), text, font=font, stroke_width=2)
            tw = max(1, bbox[2] - bbox[0])
            th = max(1, bbox[3] - bbox[1])
            pad_x = max(16, px_size // 2)
            pad_y = max(10, px_size // 3)
            img_w = min(vid_w - 20, tw + pad_x * 2)
            img_h = th + pad_y * 2

            img = Image.new("RGBA", (img_w, img_h), (0, 0, 0, 0))
            draw = ImageDraw.Draw(img)
            draw.rounded_rectangle(
                [(0, 0), (img_w - 1, img_h - 1)],
                radius=max(8, px_size // 3),
                fill=(0, 0, 0, 175),
            )
            tx = max(pad_x, (img_w - tw) // 2) - bbox[0]
            ty = pad_y - bbox[1]
            draw.text(
                (tx, ty),
                text,
                font=font,
                fill=(255, 255, 255, 255),
                stroke_width=2,
                stroke_fill=(0, 0, 0, 255),
            )
            png_path = cue_dir / f"cue_{idx:04d}.png"
            img.save(png_path, format="PNG")
            cue_pngs.append((start, end, png_path))

        # Overlay cues in batches of 25 to keep FFmpeg filtergraph compact
        current_in = input_path
        batch_size = 25
        total_batches = max(1, (len(cue_pngs) + batch_size - 1) // batch_size)
        for batch_num, b_idx in enumerate(range(0, len(cue_pngs), batch_size)):
            batch = cue_pngs[b_idx : b_idx + batch_size]
            is_last = b_idx + batch_size >= len(cue_pngs)
            batch_out = output_path if is_last else (cue_dir / f"batch_{b_idx}.mp4")

            inputs = ["-i", str(current_in)]
            fc_parts: list[str] = []
            cur_v = "0:v"
            for i, (start, end, png_path) in enumerate(batch, start=1):
                inputs.extend(["-i", str(png_path)])
                next_v = f"v{i}"
                fc_parts.append(
                    f"[{cur_v}][{i}:v]overlay=(W-w)/2:H-h-{margin_v}:enable='between(t,{start:.3f},{end:.3f})'[{next_v}]"
                )
                cur_v = next_v

            args = [
                *inputs,
                "-filter_complex",
                ";".join(fc_parts),
                "-map",
                f"[{cur_v}]",
                *(["-map", "0:a?", "-c:a", "copy"] if has_audio else ["-an"]),
                *self.runner.video_encoder_args(preset="medium", crf=18),
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(batch_out),
            ]
            batch_cb = (
                (lambda f, bn=batch_num: progress_cb((bn + f) / total_batches))
                if progress_cb is not None
                else None
            )
            await self.runner.run_ffmpeg(args, progress_cb=batch_cb, duration_sec=duration_sec)
            current_in = batch_out

    @staticmethod
    def _group_dub_turns(
        segments: list[TranscriptSegment],
        max_gap_sec: float = 0.75,
        max_chars: int = 200,
    ) -> list[tuple[float, float, str]]:
        """Group consecutive transcript segments into timed spoken turns for synced dubbing."""
        turns: list[tuple[float, float, str]] = []
        for seg in segments:
            text = seg.text.strip()
            if not text:
                continue
            start = max(0.0, float(seg.start))
            end = max(start + 0.1, float(seg.end))
            if not turns:
                turns.append((start, end, text))
                continue
            prev_start, prev_end, prev_text = turns[-1]
            gap = start - prev_end
            if gap <= max_gap_sec and len(prev_text) + 1 + len(text) <= max_chars:
                turns[-1] = (prev_start, max(prev_end, end), f"{prev_text} {text}")
            else:
                turns.append((start, end, text))
        return turns

    async def _assemble_synced_dub_wav(
        self,
        turns_with_wavs: list[tuple[float, float, Path]],
        output_wav: Path,
        total_duration_sec: float,
    ) -> Path:
        """Place synthesized turn WAVs onto a full-duration synced PCM timeline."""
        import array
        import tempfile
        import wave

        sample_rate = 24000
        total_samples = max(int(max(total_duration_sec, 0.5) * sample_rate), sample_rate // 2)
        timeline = array.array("h", [0]) * total_samples
        cursor = 0

        with tempfile.TemporaryDirectory(prefix="dub_sync_") as tmp_dir:
            tmp_root = Path(tmp_dir)
            for idx, (t_start, t_end, wav_path) in enumerate(turns_with_wavs):
                norm_wav = tmp_root / f"norm_{idx:04d}.wav"
                await self.runner.run_ffmpeg(
                    [
                        "-i",
                        str(wav_path),
                        "-vn",
                        "-ac",
                        "1",
                        "-ar",
                        str(sample_rate),
                        "-c:a",
                        "pcm_s16le",
                        str(norm_wav),
                    ]
                )
                with wave.open(str(norm_wav), "rb") as wf:
                    raw_frames = wf.readframes(wf.getnframes())
                seg_samples = array.array("h")
                seg_samples.frombytes(raw_frames)
                if not seg_samples:
                    continue

                seg_dur = len(seg_samples) / sample_rate
                next_start = (
                    turns_with_wavs[idx + 1][0]
                    if idx + 1 < len(turns_with_wavs)
                    else max(total_duration_sec, t_end)
                )
                available = max(0.4, next_start - t_start)

                # Gently speed up (up to 1.25x) if translated speech runs noticeably longer than its slot
                if seg_dur > available * 1.15 and available > 0.5:
                    tempo = min(1.25, max(1.02, seg_dur / available))
                    sped_wav = tmp_root / f"sped_{idx:04d}.wav"
                    try:
                        await self.runner.run_ffmpeg(
                            [
                                "-i",
                                str(norm_wav),
                                "-af",
                                f"atempo={tempo:.3f}",
                                "-ac",
                                "1",
                                "-ar",
                                str(sample_rate),
                                "-c:a",
                                "pcm_s16le",
                                str(sped_wav),
                            ]
                        )
                        with wave.open(str(sped_wav), "rb") as wf:
                            seg_samples = array.array("h")
                            seg_samples.frombytes(wf.readframes(wf.getnframes()))
                    except Exception:
                        pass

                start_idx = max(int(t_start * sample_rate), cursor)
                end_idx = start_idx + len(seg_samples)
                if end_idx > len(timeline):
                    timeline.extend([0] * (end_idx - len(timeline)))
                timeline[start_idx:end_idx] = seg_samples
                cursor = end_idx + int(0.04 * sample_rate)

        output_wav.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(output_wav), "wb") as out_wf:
            out_wf.setnchannels(1)
            out_wf.setsampwidth(2)
            out_wf.setframerate(sample_rate)
            out_wf.writeframes(timeline.tobytes())
        return output_wav

    async def _apply_voice_dub(
        self,
        input_path: Path,
        output_path: Path,
        dub_audio_path: Path,
        keep_background_audio: bool,
        has_audio: bool,
    ) -> None:
        """Replace original voice (or mix over ducked original audio) preserving full video duration."""
        probe = await self.runner.probe(input_path)
        video_dur = float(probe.get("duration_sec") or 0.0)
        trim_expr = f",atrim=0:{video_dur:.3f},asetpts=PTS-STARTPTS" if video_dur > 0.0 else ""

        if keep_background_audio and has_audio:
            args = [
                "-i",
                str(input_path),
                "-i",
                str(dub_audio_path),
                "-filter_complex",
                f"[0:a]volume=0.14[bg];[1:a]aresample=48000,apad{trim_expr}[fg];"
                "[bg][fg]amix=inputs=2:duration=first:dropout_transition=2:normalize=0[aout]",
                "-map",
                "0:v",
                "-map",
                "[aout]",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(output_path),
            ]
        else:
            args = [
                "-i",
                str(input_path),
                "-i",
                str(dub_audio_path),
                "-filter_complex",
                f"[1:a]aresample=48000,apad{trim_expr}[aout]",
                "-map",
                "0:v",
                "-map",
                "[aout]",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(output_path),
            ]
        await self.runner.run_ffmpeg(args)

    async def _remove_silences(
        self,
        input_path: Path,
        output_path: Path,
        noise_db: float,
        min_silence_sec: float,
        padding_sec: float,
        has_audio: bool,
        control: JobControlHandle | None = None,
    ) -> Path:
        """Detect silent gaps via FFmpeg silencedetect and concatenate non-silent segments."""
        probe = await self.runner.probe(input_path)
        total_dur = float(probe.get("duration_sec") or 0.0)
        if total_dur <= 0 or not has_audio:
            shutil.copy2(input_path, output_path)
            return output_path

        def _detect() -> str:
            proc = subprocess.run(
                [
                    self.runner.ffmpeg_bin,
                    "-i",
                    str(input_path),
                    "-af",
                    f"silencedetect=noise={noise_db}dB:d={min_silence_sec}",
                    "-f",
                    "null",
                    "-",
                ],
                capture_output=True,
                text=True,
                timeout=min(self.runner.timeout_sec, 180),
                check=False,
            )
            return proc.stderr or ""

        stderr_out = await asyncio.to_thread(_detect)
        starts = [float(m) for m in re.findall(r"silence_start:\s*([0-9.]+)", stderr_out)]
        ends = [float(m) for m in re.findall(r"silence_end:\s*([0-9.]+)", stderr_out)]
        if not starts:
            shutil.copy2(input_path, output_path)
            return output_path

        # Build active (non-silent) intervals
        silences: list[tuple[float, float]] = []
        for idx, st in enumerate(starts):
            en = ends[idx] if idx < len(ends) else total_dur
            silences.append((st, en))

        keep: list[tuple[float, float]] = []
        cursor = 0.0
        for s_start, s_end in silences:
            seg_end = min(total_dur, s_start + padding_sec)
            if seg_end - cursor >= 0.15:
                keep.append((max(0.0, cursor - padding_sec), seg_end))
            cursor = s_end
        if total_dur - cursor >= 0.15:
            keep.append((max(0.0, cursor - padding_sec), total_dur))

        if not keep or (len(keep) == 1 and keep[0][0] <= 0.05 and keep[0][1] >= total_dur - 0.05):
            shutil.copy2(input_path, output_path)
            return output_path

        fc_parts: list[str] = []
        cat_inputs: list[str] = []
        for i, (st, en) in enumerate(keep):
            fc_parts.append(f"[0:v]trim=start={st:.3f}:end={en:.3f},setpts=PTS-STARTPTS[v{i}]")
            fc_parts.append(f"[0:a]atrim=start={st:.3f}:end={en:.3f},asetpts=PTS-STARTPTS[a{i}]")
            cat_inputs.append(f"[v{i}][a{i}]")
        fc_parts.append(f"{''.join(cat_inputs)}concat=n={len(keep)}:v=1:a=1[vout][aout]")

        args = [
            "-i",
            str(input_path),
            "-filter_complex",
            ";".join(fc_parts),
            "-map",
            "[vout]",
            "-map",
            "[aout]",
            *self.runner.video_encoder_args(preset="medium", crf=18),
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(output_path),
        ]
        await self.runner.run_ffmpeg(args, control=control)
        return output_path

    async def _export_rendition(
        self,
        master_path: Path,
        output_path: Path,
        width: int,
        height: int,
        has_audio: bool,
        focus_x: float = 0.5,
        focus_y: float = 0.5,
        layout: str = "crop",
        progress_cb: Callable[[float], None] | None = None,
        duration_sec: float | None = None,
    ) -> None:
        if layout in ("blur_bg", "smart_body", "split_screen"):
            fc = _vertical_layout_filter_complex(
                width, height, layout=layout, focus_x=focus_x, focus_y=focus_y
            )
            args = [
                "-i",
                str(master_path),
                "-filter_complex",
                fc,
                "-map",
                "[vout]",
                *(["-map", "0:a", "-c:a", "copy"] if has_audio else ["-an"]),
                *self.runner.video_encoder_args(preset="medium", crf=20),
                "-pix_fmt",
                "yuv420p",
                "-movflags",
                "+faststart",
                str(output_path),
            ]
        else:
            vf = _reframe_filter(width, height, mode="crop", focus_x=focus_x, focus_y=focus_y)
            args = [
                "-i",
                str(master_path),
                "-vf",
                vf,
                *self.runner.video_encoder_args(preset="medium", crf=20),
                "-pix_fmt",
                "yuv420p",
                *(["-c:a", "copy"] if has_audio else ["-an"]),
                "-movflags",
                "+faststart",
                str(output_path),
            ]
        await self.runner.run_ffmpeg(args, progress_cb=progress_cb, duration_sec=duration_sec)

    @staticmethod
    def _make_artifact(
        kind: str, path: Path, mime_type: str, metadata: dict[str, Any]
    ) -> RenderedArtifact:
        return RenderedArtifact(
            artifact_id=f"art_{uuid.uuid4().hex[:12]}",
            kind=kind,  # type: ignore[arg-type]
            path=str(path),
            sha256=sha256_file(path),
            size_bytes=path.stat().st_size,
            mime_type=mime_type,
            metadata=metadata,
        )

