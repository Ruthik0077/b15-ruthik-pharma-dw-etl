# ============================================================
# SCRIPT NAME        : logging_setup.py
#
# OBJECTIVE          : Configure timestamped file and console logging.
#
# INPUT              : Script name
#
# OUTPUT             : logs/<script>_YYYYMMDD_HHMMSS_microseconds.log
#
# LOG OUTPUT         : logs/<script>_YYYYMMDD_HHMMSS_microseconds.log
# CREATED BY         : Ruthik
# CREATED DATE       : 2026-12-21
# MODIFIED BY        : Ruthik
# ============================================================

# ============================================================
# PSEUDOCODE
# ============================================================
#
# START
#
# 1. Create the logs directory.
#
# 2. Build a timestamped file name.
#
# 3. Configure file and console output.
#
# END
# ============================================================


"""Create a timestamped file log and console output for each execution."""
import logging
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# ============================================================
# STEP 1: CONFIGURE LOGGING
# ============================================================

def configure_logging(script_name):
    log_dir = ROOT / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    log_file = log_dir / f"{script_name}_{timestamp}.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.FileHandler(log_file, encoding="utf8"), logging.StreamHandler()],
        force=True,
    )
    logging.getLogger("mysql.connector").setLevel(logging.WARNING)
    return log_file
