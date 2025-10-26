from cachier import cachier, set_global_params

CACHE_FOLDER = f"./data/cache"

set_global_params(
    cache_dir=CACHE_FOLDER,
    separate_files=True)

