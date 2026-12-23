"""Make a Moonia carousel or vertical motion graphic. Works offline."""
import argparse
import json
import math
import random
import shutil
import subprocess
import textwrap
from functools import lru_cache
from pathlib import Path
from urllib.parse import urlsplit
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1] / "skills"
SIGNS = "Овен Телец Близнецы Рак Лев Дева Весы Скорпион Стрелец Козерог Водолей Рыбы".split()
DURATIONS = (4, 3, 6, 6, 6)
FPS = 24


@lru_cache(None)
def font(size):
    for name in ([args.font] if args.font else ["Arial.ttf", "DejaVuSans.ttf"]):
        try:
            f = ImageFont.truetype(name, size)
            if bytes(f.getmask("Я")) != bytes(f.getmask("Ж")):
                return f
        except OSError:
            pass
    raise SystemExit("Укажи кириллический шрифт через --font файл.ttf")


def center(draw, x, y, s, size, width, rows, color):
    for n in range(size, round(size * .78), -1):
        face = font(n)
        for limit in range(min(len(s), 64), 0, -1):
            lines = textwrap.wrap(s, limit, break_long_words=False)
            if len(lines) > rows:
                break
            if all(face.getlength(line) <= width for line in lines):
                for i, line in enumerate(lines):
                    dy = (i - (len(lines) - 1) / 2) * n * 1.17
                    draw.text((x, y + dy), line, font=face, fill=color, anchor="mm")
                return
    raise ValueError("Сократи фразу " + s)


def cards(out, data):
    if len(data["lines"]) != 12:
        raise ValueError("Нужны 12 подписей")
    sheet = Image.open(args.art or ROOT / "moonia-carousel/scenes.webp").convert("RGB")
    w, h = sheet.width // 4, sheet.height // 3
    if w != h:
        raise ValueError("Сетка из 4 × 3 квадратов")
    ink = "#181629"
    for i, (sign, line) in enumerate(zip(SIGNS, data["lines"])):
        pic = Image.new("RGB", (1080, 1350), "#F6F4FB")
        x, y = i % 4 * w, i // 4 * h
        tile = sheet.crop((x + 3, y + 3, x + w - 3, y + h - 3))
        pic.paste(tile.resize((758, 758), Image.Resampling.LANCZOS), (161, 236))
        d = ImageDraw.Draw(pic)
        center(d, 540, 81, data["title"], 48, 978, 1, ink)
        center(d, 540, 168, sign, 91, 978, 1, ink)
        center(d, 540, 1110, line, 52, 952, 3, ink)
        d.text((66, 1272), f"{i+1:02} / 12", font=font(33), fill="#655981", anchor="lm")
        d.text((1014, 1272), "moonia", font=font(44), fill=ink, anchor="rm")
        pic.save(out / f"card-{i+1:02}.png")


def video(out, data):
    if len(data) != 4 or not shutil.which("ffmpeg"):
        raise SystemExit("Нужны 4 сцены и FFmpeg с libx264")
    data.append([benefit, cta])
    notes = []
    clock = 0
    rng = random.Random(48)
    stars = [(rng.randrange(540), rng.randrange(960), rng.random()*5) for _ in range(124)]
    layers = []
    for j, ((title, line), seconds) in enumerate(zip(data, DURATIONS)):
        notes.append(f"{clock:02}–{clock + seconds:02} с   {title}. {line}")
        clock += seconds
        layer = Image.new("RGBA", (540, 960))
        d = ImageDraw.Draw(layer)
        center(d, 256, 115, "m o o n i a", 19, 400, 1, "#CABDFF")
        center(d, 256, 225, title, 40, 438, 3, "#FFFFFF")
        if line:
            center(d, 256, 690, line, 30, 414, 4, "#FFE0BA")
        layers.append(layer)
    (out / "voice.txt").write_text("\n".join(notes), encoding="utf8")
    cmd = ["ffmpeg", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "540x960", "-r", str(FPS), "-i", "pipe:0"]
    if args.voice:
        cmd.extend(["-i", str(args.voice.resolve()), "-map", "0:v", "-map", "1:a:0",
                    "-c:a", "aac", "-af", "apad", "-shortest"])
    cmd.extend(["-vf", "scale=1080:1920:flags=lanczos", "-c:v", "libx264", "-crf", "18",
                "-preset", "veryfast", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                str(out / "moonia.mp4")])
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        frame = 0
        for j, seconds in enumerate(DURATIONS):
            for step in range(FPS * seconds):
                t = frame / FPS
                im = Image.new("RGB", (540, 960), "#100C23")
                d = ImageDraw.Draw(im)
                for x, y, phase in stars:
                    level = int(71 + 49 * math.sin(2 * t + phase))
                    sy = (y - 6*t) % 960
                    d.ellipse((x, sy, x+2, sy+2), fill=(level, level, level+32))
                for k in range(2):
                    if j == 2 + (1-k):
                        continue
                    x = 256 if j in (2, 3) else (148, 364)[k]
                    y = 448 + math.sin(t*1.6 + k*math.pi)*11
                    radius = (94 if j in (2, 3) else 68) * (1 + .04*math.sin(3*t))
                    color = ("#BAA8FF", "#FFBB75")[k]
                    for m in range(16):
                        a = m*math.pi/8 + t*.28
                        d.line([(x + r*math.cos(a), y + r*math.sin(a))
                                for r in (radius+10, radius+14+8*k)], fill=color, width=2)
                    d.ellipse((x-radius, y-radius, x+radius, y+radius), fill=color)
                    if k == 0:
                        d.ellipse((x-radius*.52, y-radius, x+radius, y+radius*.65), fill="#100C23")
                im.paste(layers[j], mask=layers[j])
                if j == 1:
                    d.text((256, 668), str(3-step//FPS), font=font(63), fill="white", anchor="mm")
                d.rectangle((54, 798, 54 + 402 * frame/(FPS*clock), 800), fill="#A792FF")
                proc.stdin.write(im.tobytes())
                frame += 1
        proc.stdin.close()
        if proc.wait():
            raise SystemExit("Не удалось собрать MP4")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("format", choices=["cards", "short"])
    p.add_argument("output", type=Path)
    p.add_argument("--page", choices=["quiz", "main"], required=True)
    p.add_argument("--placement", choices=["profile", "post"], required=True)
    p.add_argument("--link")
    p.add_argument("--copy", type=Path)
    p.add_argument("--font")
    p.add_argument("--art", type=Path)
    p.add_argument("--voice", type=Path)
    args = p.parse_args()
    if args.link:
        url = urlsplit(args.link)
        if url.scheme != "https" or not url.hostname or url.username or any(c.isspace() for c in args.link):
            p.error("Нужна одна HTTPS-ссылка")
    profile = args.placement == "profile"
    if args.page == "quiz":
        benefit = "Узнай, в каком знаке твоя Луна"
        cta = "Бесплатный тест в шапке профиля" if profile else "Пройди бесплатный тест по ссылке в посте"
    else:
        benefit = "Посмотри фазу Луны в календаре Moonia"
        cta = "Ссылка в шапке профиля" if profile else "Ссылка в посте"
    out = args.output
    out.mkdir(parents=True, exist_ok=False)
    is_cards = args.format == "cards"
    source = "moonia-carousel/cards.json" if is_cards else "moonia-short/script.json"
    content = json.loads((args.copy or ROOT / source).read_text(encoding="utf8"))
    (cards if is_cards else video)(out, content)
    intro = "Какая из этих 12 историй про тебя?" if is_cards else "Что ты выбрала сегодня?"
    address = args.link or "{PARTNER_LINK}"
    last = cta if profile else ("Бесплатный тест" if args.page == "quiz" else "Открыть Moonia") + " → " + address
    (out / "caption.txt").write_text(f"{intro}\n\n{benefit}. {last}\n", encoding="utf8")
    if profile:
        (out / "profile.txt").write_text(address + "\n", encoding="utf8")
    if not args.link:
        print("Учебный пример без ссылки. Для публикации повтори сборку с --link.")
