# Setup Rich for nice logs and stack trace

import logging
import os
from logging import LoggerAdapter

import rich.box
import rich.traceback
from rich.panel import Panel
from rich.logging import RichHandler, Console
from rich.theme import Theme
from rich.traceback import install
import builtins

SUCCESS=70



print("INIT LOGGER")

def in_jupyter_env():
    return any(k in os.environ for k in ['JPY_PARENT_PID', 'JUPYTERHUB_USER', 'JUPYTER_PATH'])

# Récupérer le niveau de log depuis la variable d'environnement KLOGLEVEL
level_name = os.getenv("LOGLEVEL", "INFO").upper()
level = getattr(logging, level_name, logging.INFO)

_console = Console(
    force_jupyter=False,
    #force_terminal=True,
    width=150,
    theme=Theme({"logging.level.success": "green"}))

# Création du logger de base
logger = logging.getLogger("crapulopedia")
logger.setLevel(level)
logger.propagate = False



if not in_jupyter_env():
    handler = RichHandler(
        console=_console,
        rich_tracebacks=True,
        tracebacks_show_locals=True,
        show_time=True,
        show_level=True,
        show_path=True)

    logging.basicConfig(
        level=level,  # ou depuis os.environ["LOGLEVEL"]
        handlers=[handler])

    logger.addHandler(handler)

    logging.basicConfig(
        level=level,  # Niveau log
        handlers=[handler]  # Handler Rich
    )


logging.addLevelName(SUCCESS, "SUCCESS")



# Change the output format of Rich trace so that PyChrm recognize it and they are clickable
panel_init_original = Panel.__init__
def panel_init_fixed(self, *args, **kwargs):
    is_traceback_panel = "Traceback" in kwargs.get("title", "")
    if is_traceback_panel:
        box_pycharm_compatible = rich.box.MINIMAL_DOUBLE_HEAD
        kwargs["box"] = box_pycharm_compatible

        for arg in args:
            # handle rich code that passes Box as a positional arg
            if isinstance(arg, rich.box.Box):
                args = list(args)
                args.remove(arg)
                args = tuple(args)

    panel_init_original(self, *args, **kwargs)


Panel.__init__ = panel_init_fixed

# Rich traceback
if not in_jupyter_env():
    install(show_locals=True)

debug = logger.debug
info = logger.info
warning = logger.warning
error = logger.error
critical = logger.critical


def success(msg, *args) :
    logger._log(SUCCESS, msg, args)



builtin_print = builtins.print

def _print(*args, print_func=info, **kwargs):
    """Redirect print to info()"""

    sep = kwargs.pop("sep", " ")
    file = kwargs.pop("file", None)
    flush = kwargs.pop("flush", False)

    if file :
        # Don't override print to files
        builtin_print(*args, **kwargs)
        return

    text = sep.join(str(a) for a in args)
    print_func(text, stacklevel=2)

    if flush:
        _console.file.flush()



# Patch the builtinb "print"
if not in_jupyter_env():
    builtins.print = _print