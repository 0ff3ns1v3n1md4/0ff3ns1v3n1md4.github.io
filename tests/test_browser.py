#!/usr/bin/env python3
"""Browser tests. JS is used only by Playwright to inspect CSS results."""
import hashlib, struct, time, os
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]

def read(page,label,byte=False):
    vals=page.locator(f'[data-digest="{label}"] .'+('byte' if byte else 'limb')).evaluate_all('es => es.map(e => Number(getComputedStyle(e).getPropertyValue("--digit")))')
    assert len(vals)==(32 if byte else 16), (label,vals)
    return ''.join(format(int(x),'02x' if byte else '04x') for x in vals)

def check(actual,expected,label):
    assert actual==expected, f'{label}: {actual} != {expected}'
    print('PASS',label,actual,flush=True)

with sync_playwright() as p:
    browser=p.chromium.launch(executable_path=os.environ.get('CHROMIUM') or None)
    print('Chromium',browser.version,flush=True)
    page=browser.new_page()
    page.set_content((ROOT/'dist'/'index.html').read_text())
    sparkles=page.locator('[data-digest] .sparkle')
    assert sparkles.count()==4, sparkles.count()
    assert sparkles.first.evaluate('(el) => el.tagName.toLowerCase()')=='svg'
    assert sparkles.first.evaluate('(el) => getComputedStyle(el).animationName')=='sparkle-pop'
    page.emulate_media(reduced_motion='reduce')
    assert sparkles.first.evaluate('(el) => getComputedStyle(el).animationName')=='none'
    for i,data in enumerate([b'',b'abc',b'The quick brown fox jumps over the lazy dog',b'a'*55]):
        page.locator('#v'+str(i)).check()
        check(read(page,'SHA-256'),hashlib.sha256(data).hexdigest(),f'SHA-256 vector {i}')
    header=bytes.fromhex('01000000'+'00'*32+'3ba3edfd7a7b12b27ac72c3e67768f617fc81bc3888a51323a9fb8aa4b1e5e4a'+'29ab5f49'+'ffff001d'+'1dac2b7c')
    for i,nonce in enumerate([2083236893,2083236894]):
        page.locator('#n'+str(i)).check()
        first=hashlib.sha256(header[:76]+struct.pack('<I',nonce)).digest()
        double=hashlib.sha256(first).digest()
        check(read(page,'First SHA-256'),first.hex(),f'Bitcoin first SHA-256 nonce {nonce}')
        check(read(page,'SHA-256d'),double.hex(),f'Bitcoin SHA-256d nonce {nonce}')
        check(read(page,'Bitcoin display order',True),double[::-1].hex(),f'Bitcoin display nonce {nonce}')
    browser.close()
