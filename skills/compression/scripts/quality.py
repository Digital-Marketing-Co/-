#!/usr/bin/env python3
"""Create and verify a quality-first compression candidate."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


def ffmpeg(*args):
    return subprocess.run(
        ["ffmpeg", "-nostdin", "-hide_banner", "-threads", "2", *map(str, args)],
        check=True, capture_output=True, text=True,
    ).stderr


def probe(path):
    result = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)]
    )
    return json.loads(result)


def signature(streams):
    fields = ("width", "height", "pix_fmt", "avg_frame_rate", "nb_frames",
              "sample_aspect_ratio", "color_space", "color_transfer", "color_primaries",
              "color_range", "chroma_location", "side_data_list")
    return [{key: stream.get(key) for key in fields} for stream in streams
            if stream["codec_type"] == "video"]


def payload_digest(path, audio=True):
    mapping = ["-map", "0:a"] if audio else ["-map", "0"]
    return subprocess.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-i", str(path), *mapping,
        "-c", "copy", "-f", "streamhash", "-hash", "sha256", "-",
    ])


def video_candidate(source, dest, info, crf, mode):
    result = {"crf": crf}
    compact = mode == "compact"
    audio = [s for s in info["streams"] if s["codec_type"] == "audio"]
    try:
        filters = ["-vf", "fps=15,scale='min(iw,640)':-2"] if compact else []
        sound = ["-c:a", "aac", "-b:a", "48k"] if compact else ["-c:a", "copy"]
        ffmpeg("-v", "error", "-noautorotate", "-i", source, "-map", "0", *filters,
               "-c", "copy", "-c:v", "libx265", "-preset", "fast", "-crf", crf,
               "-x265-params", "pools=3:frame-threads=2:log-level=error",
               "-tag:v", "hvc1", *sound, "-movflags", "+faststart", dest)
        output = probe(dest)
        result["bytes"] = dest.stat().st_size
        duration_delta = abs(float(info["format"]["duration"]) - float(output["format"]["duration"]))
        if duration_delta > (0.08 if compact else 0.035):
            return result | {"rejected": "Duration mismatch"}
        if [s["codec_type"] for s in info["streams"]] != [s["codec_type"] for s in output["streams"]]:
            return result | {"rejected": "Track mismatch"}
        ffmpeg("-v", "error", "-xerror", "-i", dest, "-map", "0:v", "-map", "0:a?", "-f", "null", "-")
        if compact:
            return result
        if signature(info["streams"]) != signature(output["streams"]):
            return result | {"rejected": "Video geometry, timing, or color mismatch"}
        if audio and payload_digest(source) != payload_digest(dest):
            return result | {"rejected": "Audio payload mismatch"}
        log = ffmpeg("-filter_complex_threads", 2, "-noautorotate", "-i", source,
                     "-threads", 2, "-noautorotate", "-i", dest,
                     "-filter_complex", "[0:v]settb=AVTB,setpts=PTS-STARTPTS[a];"
                     "[1:v]settb=AVTB,setpts=PTS-STARTPTS[b];[a][b]ssim",
                     "-an", "-f", "null", "-")
        score = float(re.findall(r"All:([0-9.]+)", log)[-1])
        result["ssim"] = score
        return result if score >= 0.985 else result | {"rejected": "SSIM below 0.985"}
    except (subprocess.SubprocessError, ValueError, IndexError, KeyError, OSError):
        return result | {"rejected": "Encoding or verification failed"}


def file_digest(stream):
    return hashlib.file_digest(stream, "sha256").digest()


def compress(source, folder, mode="quality"):
    original_size = source.stat().st_size
    candidates = []
    winner = source
    report = {"profile": mode, "original_bytes": original_size, "candidates": candidates}
    with tempfile.TemporaryDirectory() as temporary:
        scratch = Path(temporary)
        if mode != "exact" and source.suffix.lower() in {".mp4", ".mov"} and all(
            shutil.which(tool) for tool in ("ffmpeg", "ffprobe")
        ):
            info = probe(source)
            videos = [s for s in info["streams"] if s["codec_type"] == "video"]
            if len(videos) == 1 and not videos[0].get("disposition", {}).get("attached_pic"):
                crfs = (18, 22, 26) if mode == "quality" else (32, 36)
                paths = [scratch / f"{crf}.mp4" for crf in crfs]
                with ThreadPoolExecutor(max_workers=2) as pool:
                    jobs = [pool.submit(video_candidate, source, path, info, crf, mode)
                            for crf, path in zip(crfs, paths)]
                    candidates.extend(job.result() for job in jobs)
                passing = [(item["bytes"], path, item) for path, item in zip(paths, candidates)
                           if "rejected" not in item and item["bytes"] < original_size]
                if passing:
                    _, winner, report["selected"] = min(passing)
        else:
            archive = scratch / "lossless.gz"
            with source.open("rb") as input_file, gzip.open(archive, "wb", compresslevel=9) as compressed:
                shutil.copyfileobj(input_file, compressed)
            if archive.stat().st_size < original_size:
                with source.open("rb") as input_file, gzip.open(archive, "rb") as restored:
                    if file_digest(input_file) == file_digest(restored):
                        winner = archive
        if winner == source:
            name = f"{source.stem}-CMPRSS{source.suffix}"
        elif winner.suffix == ".gz":
            name = f"{source.name}.gz"
        else:
            name = f"{source.stem}-CMPRSS.mp4"
        folder.mkdir(parents=True, exist_ok=True)
        out = folder / name
        with out.open("xb") as target, winner.open("rb") as candidate:
            shutil.copyfileobj(candidate, target)
    return out, report | {"bytes": out.stat().st_size, "retained_original": winner == source}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mode", choices=("quality", "exact", "compact"), default="quality")
    args = parser.parse_args()
    output, report = compress(args.input, args.out, args.mode)
    print(json.dumps(report | {"file": str(output)}, indent=2))
