from pathlib import Path
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
ROOT = Path(__file__).resolve().parents[1]
TEMP = "temperature_2m"
HUM = "relative_humidity_2m"
WIND = "wind_speed_10m"
LIMITS = {TEMP: (-20, 60), HUM: (0, 100), WIND: (0, 400), "rainfall_mm": (0, 2000)}
