#!/usr/bin/env python3
"""15/12/2026 : rafraîchit le cache crypto BTC/ETH du recalcul quotidien (jamais bloquant).

- Bougies hebdo Binance BTCUSDT / ETHUSDT (data/crypto/binance_*_1w.json)
- CoinMetrics quotidien BTC / ETH (data/crypto/coinmetrics_{btc,eth}_daily.json)
- Fear & Greed crypto alternative.me (data/crypto/alternative_fng.json)

Chaque source est indépendante : téléchargement dans un fichier temporaire, contrôle du format,
puis remplacement atomique. Si une source est en panne ou renvoie des données invalides, un
avertissement clair est écrit dans le journal et l'ancien fichier est conservé.
Contrôle de fraîcheur : avertissement si la dernière bougie hebdo BTC ou ETH a commencé il y a plus de 8 jours.
Sort toujours avec le code 0.
"""
import json, os, sys, tempfile, time, urllib.request, datetime as D

ROOT = os.path.abspath(os.environ.get('APEX_ROOT') or os.path.join(os.path.dirname(__file__), '..'))
C = os.path.join(ROOT, 'data', 'crypto')
WARN = []


def get(url, timeout=60):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode('utf-8'))


def save_atomic(path, obj):
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix='.tmp_')
    with os.fdopen(fd, 'w', encoding='utf-8') as f:
        json.dump(obj, f)
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


def refresh(label, path, fetch, check):
    try:
        obj = fetch()
        check(obj)
        save_atomic(path, obj)
        print(f'crypto : {label} rafraîchi')
    except Exception as e:  # noqa: BLE001
        msg = f'AVERTISSEMENT crypto : {label} indisponible ({type(e).__name__}: {e}) ; ancien fichier conservé ({os.path.basename(path)})'
        print(msg)
        WARN.append(msg)


def check_binance(k):
    assert isinstance(k, list) and len(k) > 100, 'format inattendu'
    assert all(isinstance(x, list) and len(x) >= 7 for x in k[-5:]), 'bougies invalides'
    assert float(k[-1][4]) > 0, 'clôture invalide'


def fetch_cm(asset):
    url = (f"https://community-api.coinmetrics.io/v4/timeseries/asset-metrics?assets={asset}"
           "&metrics=PriceUSD,CapMrktCurUSD&frequency=1d&page_size=10000&start_time=2010-01-01")
    r = []
    while url:
        d = get(url, 90)
        r += d['data']
        url = d.get('next_page_url')
    return r


def check_cm(r):
    assert isinstance(r, list) and len(r) > 1000, 'série trop courte'
    assert r[-1].get('PriceUSD'), 'dernier prix manquant'


def check_fng(d):
    assert isinstance(d, dict) and isinstance(d.get('data'), list) and d['data'], 'format inattendu'
    assert 0 <= int(d['data'][0]['value']) <= 100


def freshness():
    now = time.time() * 1000
    for s in ('BTCUSDT', 'ETHUSDT'):
        p = os.path.join(C, f'binance_{s}_1w.json')
        try:
            last = json.load(open(p))[-1][0]
            age = (now - last) / 86400000
            deb = D.datetime.fromtimestamp(last / 1000, D.timezone.utc).date().isoformat()
            if age > 8:
                msg = f'AVERTISSEMENT crypto : bougies hebdo {s} périmées (dernière semaine commencée le {deb}, {age:.1f} jours)'
                print(msg); WARN.append(msg)
            else:
                print(f'crypto : bougies hebdo {s} à jour (semaine du {deb}, {age:.1f} jours)')
        except Exception as e:  # noqa: BLE001
            msg = f'AVERTISSEMENT crypto : cache hebdo {s} illisible ({e})'
            print(msg); WARN.append(msg)


def main():
    os.makedirs(C, exist_ok=True)
    for s in ('BTCUSDT', 'ETHUSDT'):
        refresh(f'Binance {s} hebdo', os.path.join(C, f'binance_{s}_1w.json'),
                lambda s=s: get(f'https://api.binance.com/api/v3/klines?symbol={s}&interval=1w&limit=1000', 30),
                check_binance)
    for a in ('btc', 'eth'):
        refresh(f'CoinMetrics {a} quotidien', os.path.join(C, f'coinmetrics_{a}_daily.json'),
                lambda a=a: fetch_cm(a), check_cm)
    refresh('Fear & Greed crypto (alternative.me)', os.path.join(C, 'alternative_fng.json'),
            lambda: get('https://api.alternative.me/fng/?limit=0&format=json', 30), check_fng)
    freshness()
    print(f'crypto : {len(WARN)} avertissement(s)' if WARN else 'crypto : cache rafraîchi sans avertissement')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print(f'AVERTISSEMENT crypto : rafraîchissement interrompu ({e}) ; recalcul poursuivi')
        sys.exit(0)
