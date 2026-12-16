import argparse
import glob
import json
import os
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.dirname(HERE)
PRESENTATION = os.path.join(DOCS, "presentation")
VIDEO = os.path.join(DOCS, "video")
OUTPUT = os.path.join(DOCS, "output")
WORK = os.path.join(OUTPUT, "video_work")
FONT = os.path.join(PRESENTATION, "fonts", "Montserrat.ttf")

ENCODE = ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-r", "30",
          "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2"]


def run(command):
    subprocess.run(command, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def duration(path):
    result = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                            check=True, capture_output=True, text=True)
    return float(result.stdout.strip())


def find_audio(audio_dir, stem):
    if not audio_dir:
        return None
    for path in sorted(glob.glob(os.path.join(audio_dir, stem + ".*"))):
        if not path.endswith(".txt"):
            return path
    return None


def badge(text):
    path = os.path.join(WORK, "badge.png")
    font = ImageFont.truetype(FONT, 34)
    font.set_variation_by_axes([800])
    width = int(font.getlength(text)) + 56
    image = Image.new("RGBA", (width, 64), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((0, 0, width - 1, 63), radius=32, fill=(233, 30, 99, 235))
    draw.text((28, 11), text, font=font, fill=(255, 255, 255, 255))
    image.save(path)
    return path


def slide_segment(image, seconds, first, out, audio=None):
    fade = "fade=t=in:st=0:d=0.25," if first else ""
    command = ["ffmpeg", "-y", "-loop", "1", "-framerate", "30", "-t", "%.2f" % seconds, "-i", image]
    if audio:
        command += ["-i", audio, "-af", "apad", "-map", "0:v", "-map", "1:a"]
    else:
        command += ["-f", "lavfi", "-t", "%.2f" % seconds, "-i", "anullsrc=r=48000:cl=stereo"]
    command += ["-vf", fade + "scale=1920:1080,format=yuv420p", "-t", "%.2f" % seconds] + ENCODE + [out]
    run(command)


def concat(parts, listing, out):
    with open(listing, "w", encoding="utf-8") as stream:
        for part in parts:
            stream.write("file '%s'\n" % part)
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", out])


def section_segment(section, audio, out, audio_dir=None):
    with open(os.path.join(PRESENTATION, "timeline.json"), encoding="utf-8") as stream:
        plan = [item for item in json.load(stream) if item["section"] == section]
    per_slide = {item["index"]: find_audio(audio_dir, "slide_%02d" % item["index"]) for item in plan}
    if any(per_slide.values()):
        parts, total = [], 0.0
        for position, item in enumerate(plan):
            clip = per_slide[item["index"]]
            seconds = duration(clip) + 0.35 if clip else float(item["weight"])
            path = os.path.join(WORK, "seg_%s_%02d.mp4" % (section, position))
            slide_segment(os.path.join(PRESENTATION, item["image"]), seconds, position == 0, path, clip)
            parts.append(path)
            total += seconds
        concat(parts, os.path.join(WORK, "list_%s.txt" % section), out)
        return total
    weights = [item["weight"] for item in plan]
    total = duration(audio) + 0.6 if audio else float(sum(weights))
    parts = []
    for index, item in enumerate(plan):
        seconds = total * weights[index] / sum(weights)
        path = os.path.join(WORK, "seg_%s_%02d.mp4" % (section, index))
        slide_segment(os.path.join(PRESENTATION, item["image"]), seconds, index == 0, path)
        parts.append(path)
    listing = os.path.join(WORK, "list_%s.txt" % section)
    with open(listing, "w", encoding="utf-8") as stream:
        for part in parts:
            stream.write("file '%s'\n" % part)
    command = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listing]
    if audio:
        command += ["-i", audio, "-map", "0:v", "-map", "1:a", "-af", "apad", "-t", "%.2f" % total]
    command += ENCODE + [out]
    run(command)
    return total


def flight_segment(source, speed, trim_start, trim_end, audio, out):
    length = duration(source) - trim_start - trim_end
    seconds = length / speed
    command = ["ffmpeg", "-y", "-ss", "%.2f" % trim_start, "-t", "%.2f" % length, "-i", source]
    if speed != 1:
        command += ["-i", badge("×%g прискорено" % speed)]
        graph = "[0:v]setpts=PTS/%g,scale=1920:1080[v];[v][1:v]overlay=24:64,fade=t=in:st=0:d=0.4,format=yuv420p[o]" % speed
        next_input = 2
    else:
        graph = "[0:v]scale=1920:1080,fade=t=in:st=0:d=0.4,format=yuv420p[o]"
        next_input = 1
    if audio:
        command += ["-i", audio]
        command += ["-filter_complex", graph + ";[%d:a]apad,atrim=0:%.2f[a]" % (next_input, seconds)]
    else:
        command += ["-f", "lavfi", "-t", "%.2f" % seconds, "-i", "anullsrc=r=48000:cl=stereo"]
        command += ["-filter_complex", graph]
        next_input = next_input
    audio_map = "[a]" if audio else "%d:a" % next_input
    command += ["-map", "[o]", "-map", audio_map, "-t", "%.2f" % seconds] + ENCODE + [out]
    run(command)
    return seconds


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--audio-dir", default=os.path.join(PRESENTATION, "audio"))
    parser.add_argument("--v1-speed", type=float, default=5.0)
    parser.add_argument("--v2-speed", type=float, default=5.0)
    parser.add_argument("--v2", default=os.path.join(VIDEO, "V2_obstacles.mp4"))
    parser.add_argument("--v1", default=os.path.join(VIDEO, "V1_plain.mp4"))
    parser.add_argument("--music", type=int, default=1)
    parser.add_argument("--music-volume", type=float, default=0.15)
    parser.add_argument("--v2-trim-start", type=float, default=10.0)
    parser.add_argument("--v1-trim-start", type=float, default=14.0)
    parser.add_argument("--trim-end", type=float, default=5.0)
    parser.add_argument("--out", default=os.path.join(OUTPUT, "kursova_video_vyshnevskiy_ir33.mp4"))
    arguments = parser.parse_args()

    os.makedirs(WORK, exist_ok=True)
    parts = []
    total = 0.0

    def add_section(section):
        nonlocal total
        audio = find_audio(arguments.audio_dir, "section_" + section)
        out = os.path.join(WORK, "seg_section_%s.mp4" % section)
        seconds = section_segment(section, audio, out, arguments.audio_dir)
        parts.append(out)
        total += seconds
        print("розділ", section, "%.1f с" % seconds, "(аудіо)" if audio else "(без аудіо)")

    def add_flight(name, source, speed, trim_start):
        nonlocal total
        audio = find_audio(arguments.audio_dir, "flight_" + name)
        out = os.path.join(WORK, "seg_flight_%s.mp4" % name)
        seconds = flight_segment(source, speed, trim_start, arguments.trim_end, audio, out)
        parts.append(out)
        total += seconds
        print("політ", name, "%.1f с" % seconds, "(аудіо)" if audio else "(без аудіо)")

    for section in "ABCDE":
        add_section(section)
    add_flight("V2", arguments.v2, arguments.v2_speed, arguments.v2_trim_start)
    add_flight("V1", arguments.v1, arguments.v1_speed, arguments.v1_trim_start)
    for section in "FG":
        add_section(section)

    listing = os.path.join(WORK, "list.txt")
    with open(listing, "w", encoding="utf-8") as stream:
        for part in parts:
            stream.write("file '%s'\n" % part)
    joined = os.path.join(WORK, "joined.mp4")
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listing, "-c", "copy", joined])
    music = os.path.join(PRESENTATION, "music.wav")
    if arguments.music and os.path.exists(music):
        graph = ("[0:a]loudnorm=I=-16:TP=-1.5:LRA=11,asplit=2[voice][key];[1:a]volume=%.2f[bed];"
                 "[bed][key]sidechaincompress=threshold=0.02:ratio=9:attack=40:release=700[duck];"
                 "[voice][duck]amix=inputs=2:weights=1 1:normalize=0,alimiter=limit=0.95[a]" % arguments.music_volume)
        run(["ffmpeg", "-y", "-i", joined, "-i", music, "-filter_complex", graph, "-map", "0:v", "-map", "[a]",
             "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest", arguments.out])
    else:
        run(["ffmpeg", "-y", "-i", joined, "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
             "-c:a", "aac", "-b:a", "160k", "-ar", "48000", arguments.out])
    print("готово: %s, %.0f с (%.1f хв)" % (arguments.out, total, total / 60))


if __name__ == "__main__":
    main()
