"""녹음 파일을 이 컴퓨터에서 무료로 한국어 받아쓰기 해서 transcript.md로 저장한다.

사용법: python transcribe.py 녹음.m4a [transcript.md] [모델: small|medium|large-v3]
API 키가 필요 없다 (faster-whisper, CPU).
"""
import sys
import time
from pathlib import Path

from faster_whisper import WhisperModel


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    audio = Path(sys.argv[1])
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else audio.with_name("transcript.md")
    model_name = sys.argv[3] if len(sys.argv) > 3 else "medium"

    start = time.time()
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, info = model.transcribe(str(audio), language="ko", vad_filter=True, beam_size=5)

    lines = []
    for seg in segments:
        m, s = divmod(int(seg.start), 60)
        lines.append(f"- [{m:02d}:{s:02d}] {seg.text.strip()}")
        print(lines[-1], flush=True)

    body = "\n".join(lines)
    out.write_text(
        f"# 받아쓴 글\n\n"
        f"- 원본: {audio.name} ({info.duration:.0f}초)\n"
        f"- 도구: faster-whisper `{model_name}` (로컬, 무료)\n\n"
        f"{body}\n",
        encoding="utf-8",
    )
    print(f"\n저장: {out} ({time.time() - start:.0f}초 걸림)")


if __name__ == "__main__":
    main()
