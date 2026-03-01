#!/usr/bin/env python
import yappi
from app import setup
from nicegui import ui

# Démarre le profilage (thread et wall-clock time)
yappi.set_clock_type('wall')  # ou 'cpu'
yappi.start()

try:
    setup()
    ui.run()

finally:
    yappi.stop()
    yappi.get_func_stats().save('profile.yappi', type='pstat')