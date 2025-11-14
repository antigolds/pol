from touch_cache import Settings, touch_cache
from config import PROJECT_PATH
import os
CACHE_FOLDER = os.path.join(PROJECT_PATH, "data", "cache")

Settings.cache_dir = CACHE_FOLDER
Settings.track_func = False
Settings.track_globals = False
Settings.track_files = False

cache = lambda *args : touch_cache




