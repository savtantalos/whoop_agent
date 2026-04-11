from datetime import datetime
from pathlib import Path

from slogger import Logger

_PROJECT_ROOT = Path(__file__).parent.parent
_LOG_DIR = _PROJECT_ROOT / "output" / "logs"
_LOG_DIR.mkdir(parents=True, exist_ok=True)
_LOG_FILE = _LOG_DIR / f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_whoop_agent.log"

log = Logger(
    name="whoop_agent",
    log_format="color",
    log_to_console=True,
    log_to_file=True,
    log_file=str(_LOG_FILE),
)
