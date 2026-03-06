#!/usr/bin/env python
from __future__ import annotations

import socket
import sys
import threading
import time
import uuid

from nicegui import app, ui

app.native.start_args['debug'] = True


@ui.page('/async/{name}', cache=True, extra_params={'foo': lambda _: 'bar'})
async def async_cache_test(name: str, foo: str) -> None:
    ui.markdown(f'# Async cache test: hello {name} ({foo})')
    button = ui.button('Click me')
    button.on_click(lambda _: ui.label('Clicked'))


@ui.page('/sync/{name}', cache=True, extra_params={'foo': lambda _: 'bar'})
async def sync_cache_test(name: str, foo: str) -> None:
    ui.markdown(f'# Sync cache test: hello {name} ({foo})')
    button = ui.button('Click me')
    button.on_click(lambda _: ui.label('Clicked'))


@ui.page('/')
async def index() -> None:
    ui.link('sync test', '/sync/world')
    ui.link('async test', '/async/world')


def _find_free_port() -> int:
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return int(s.getsockname()[1])


def _wait_http_ok(url: str, timeout_s: float = 5.0) -> None:
    import requests

    deadline = time.time() + timeout_s
    last_error: Exception | None = None
    while time.time() < deadline:
        try:
            r = requests.get(url, timeout=1)
            if r.status_code == 200:
                return
        except Exception as e:
            last_error = e
        time.sleep(0.1)
    raise RuntimeError(f'server not ready at {url}') from last_error


def _self_test(port: int) -> None:
    import socketio
    import requests
    from selenium import webdriver
    from selenium.webdriver.chrome.options import Options
    from selenium.webdriver.chrome.service import Service
    from selenium.webdriver.common.by import By

    base = f'http://127.0.0.1:{port}'

    # HTTP headers
    r_root = requests.get(base + '/', timeout=2)
    assert r_root.status_code == 200
    assert r_root.headers.get('cache-control') == 'no-store'
    assert '__nicegui_client_id_seed=' in (r_root.headers.get('set-cookie') or '')

    r_sync = requests.get(base + '/sync/world', timeout=2)
    assert r_sync.status_code == 200
    assert 'cache-control' not in {k.lower() for k in r_sync.headers.keys()}
    assert 'set-cookie' not in {k.lower() for k in r_sync.headers.keys()}
    assert 'client_id' not in r_sync.text

    # Socket.IO protocol smoke test (server creates client on handshake for cached pages)
    tab_id = str(uuid.uuid4())
    client_id = str(uuid.uuid4())
    doc_id = str(uuid.uuid4())
    cookie_header = f'__nicegui_client_id_{tab_id}={client_id}'

    sio = socketio.Client(logger=False, engineio_logger=False, reconnection=False)
    sio.connect(base, socketio_path='_nicegui_ws/socket.io', headers={'Cookie': cookie_header}, wait_timeout=5)
    ok = sio.call('handshake', {
        'tab_id': tab_id,
        'old_tab_id': None,
        'document_id': doc_id,
        'next_message_id': 0,
        'page_url': base + '/sync/world',
    }, timeout=5)
    assert ok is True
    sio.disconnect()

    # Headless browser test: no WS on load for cache=True; WS after click.
    from pathlib import Path
    chromedriver_candidates = sorted(
        (Path.home() / '.cache/selenium/chromedriver/linux64').glob('*/chromedriver'),
        key=lambda p: p.parent.name,
        reverse=True,
    )
    if not chromedriver_candidates:
        raise RuntimeError('No cached chromedriver found under ~/.cache/selenium/chromedriver/linux64')
    chromedriver = str(chromedriver_candidates[0])
    chrome_bin = '/snap/bin/chromium'
    debug_port = _find_free_port()

    opts = Options()
    opts.binary_location = chrome_bin
    opts.add_argument('--headless=new')
    opts.add_argument('--no-sandbox')
    opts.add_argument('--disable-dev-shm-usage')
    opts.add_argument('--disable-gpu')
    opts.add_argument(f'--remote-debugging-port={debug_port}')
    opts.add_argument('--window-size=1280,800')
    opts.add_argument('--no-first-run')
    opts.add_argument('--no-default-browser-check')
    opts.add_argument('--disable-background-networking')

    driver = webdriver.Chrome(service=Service(executable_path=chromedriver), options=opts)
    try:
        driver.get(base + '/sync/world')
        time.sleep(1)
        assert driver.execute_script('return window.socket === undefined')
        driver.find_element(By.XPATH, "//button[contains(., 'Click me')]").click()
        deadline = time.time() + 6
        while time.time() < deadline:
            if not driver.execute_script('return window.did_handshake === true'):
                time.sleep(0.1)
                continue
            try:
                driver.find_element(By.XPATH, "//*[contains(., 'Clicked')]")
                break
            except Exception:
                time.sleep(0.1)
        else:
            socket_defined = driver.execute_script('return window.socket !== undefined')
            did_handshake = driver.execute_script('return window.did_handshake === true')
            body_text = driver.find_element(By.TAG_NAME, 'body').text[:500]
            raise AssertionError(f'handshake/click did not update UI (socket_defined={socket_defined}, did_handshake={did_handshake})\\n{body_text}')

        driver.get(base + '/')
        deadline = time.time() + 6
        while time.time() < deadline:
            if driver.execute_script('return window.socket !== undefined && window.did_handshake === true'):
                break
            time.sleep(0.1)
        else:
            raise AssertionError('non-cached page did not connect immediately')
    finally:
        driver.quit()


def _run(port: int, *, reload: bool) -> None:
    ui.run(show=False, prod_js=False, port=port, reload=reload)


if __name__ in {"__main__", "__mp_main__"}:
    if '--self-test' in sys.argv:
        port = _find_free_port()
        t = threading.Thread(target=lambda: _run(port, reload=False), daemon=True)
        t.start()
        _wait_http_ok(f'http://127.0.0.1:{port}/')
        _self_test(port)
        print('SELF-TEST OK')
        sys.exit(0)
    port = 8089
    _run(port, reload=True)