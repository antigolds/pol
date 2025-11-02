from touch_cache import Settings, touch_cache

CACHE_FOLDER = f"./data/cache"

Settings.cache_dir = CACHE_FOLDER
Settings.track_func = False
Settings.track_globals = False
Settings.track_files = False

cache = lambda *args : touch_cache




