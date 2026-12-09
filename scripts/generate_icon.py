from pathlib import Path

from PIL import Image, ImageDraw


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
SIZE = 256

image = Image.new("RGBA", (SIZE, SIZE), (0, 0, 0, 0))
draw = ImageDraw.Draw(image)
draw.rounded_rectangle((14, 14, 242, 242), radius=56, fill="#171D29")
points = [(50, 138), (82, 138), (103, 82), (131, 184), (156, 115), (205, 115)]
draw.line(points, fill="#9297FF", width=17, joint="curve")
for x, y in (points[0], points[-1]):
    draw.ellipse((x - 8, y - 8, x + 8, y + 8), fill="#9297FF")

ASSETS.mkdir(exist_ok=True)
image.save(ASSETS / "deskpulse.png")
image.save(ASSETS / "deskpulse.ico", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print(ASSETS / "deskpulse.ico")
