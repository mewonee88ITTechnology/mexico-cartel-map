"""Share the atlas from this PC.

Usage:
    python scripts/share.py start    # copy index.html, serve it locally, open a public Cloudflare quick tunnel
    python scripts/share.py status   # show current URLs / whether they are alive
    python scripts/share.py stop     # stop the local server and the tunnel

Needs: Python 3 (http.server) and internet access for the first cloudflared download.
The public trycloudflare.com URL works while this script's processes are running;
on the next `start` it changes. For people on the same Wi-Fi, the local URL works
without the tunnel at all.
"""
import ctypes
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding='utf-8')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHARE = os.path.join(ROOT, 'share')
TOOLS = os.path.join(ROOT, 'tools')
STATUS = os.path.join(SHARE, 'status.json')
HTTP_LOG = os.path.join(SHARE, 'http.log')
TUNNEL_LOG = os.path.join(SHARE, 'cloudflared.log')
TUNNEL_ERR = os.path.join(SHARE, 'cloudflared.err.log')
CLOUDFLARED = os.path.join(TOOLS, 'cloudflared.exe')
CF_URL = 'https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe'
DEFAULT_PORT = 8787
CREATE_FLAGS = 0x00000008 | 0x00000200 | 0x08000000  # DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW


def lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(('8.8.8.8', 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return '127.0.0.1'


def port_free(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(('0.0.0.0', port))
        return True
    except OSError:
        return False
    finally:
        s.close()


def pid_alive(pid):
    if not pid:
        return False
    try:
        out = subprocess.run(['tasklist', '/FI', 'PID eq %d' % int(pid), '/NH'], capture_output=True, text=True, timeout=10).stdout
        return str(int(pid)) in out
    except Exception:
        return False


def kill_pid(pid):
    if not pid:
        return
    subprocess.run(['taskkill', '/PID', str(int(pid)), '/T', '/F'], capture_output=True, text=True, timeout=15)


def load_status():
    try:
        with open(STATUS, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return None


def fetch(url, timeout=20):
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (atlas-share-check)'})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def resolve_doh(host):
    """A-records via DNS-over-HTTPS: local VPN/router DNS sometimes lags or returns AAAA only."""
    import json as _json
    for base in ('https://dns.google/resolve?name=%s&type=A', 'https://cloudflare-dns.com/dns-query?name=%s&type=A'):
        try:
            req = urllib.request.Request(base % host, headers={'accept': 'application/dns-json', 'User-Agent': 'Mozilla/5.0'})
            with urllib.request.urlopen(req, timeout=10) as r:
                d = _json.loads(r.read().decode('utf-8'))
            ips = [a['data'] for a in d.get('Answer', []) if a.get('type') == 1]
            if ips:
                return ips
        except Exception:
            pass
    return []


def verify_public(url, size):
    """Check the public URL end-to-end. Falls back to curl pinned to a DoH-resolved edge IP."""
    last_err = ''
    host = url.split('//', 1)[1].split('/', 1)[0]
    for _ in range(8):
        try:
            code, body = fetch(url + '/index.html', timeout=15)
            if code == 200 and len(body) == size:
                return True, ''
            last_err = 'HTTP %s, %d байт' % (code, len(body))
        except Exception as e:
            last_err = str(e)
        time.sleep(1.5)
    ips = resolve_doh(host)
    tmp = os.path.join(SHARE, '.verify.tmp')
    for ip in ips[:3]:
        try:
            r = subprocess.run(['curl.exe', '-sS', '-m', '30', '--resolve', '%s:443:%s' % (host, ip), '-o', tmp, '-w', '%{http_code}', url + '/index.html'],
                               capture_output=True, text=True, timeout=40)
            got = os.path.getsize(tmp) if os.path.exists(tmp) else 0
            if r.stdout.strip() == '200' and got == size:
                return True, '(через IP %s, локальный DNS ещё не обновился)' % ip
            last_err = 'curl HTTP %s, %d байт' % (r.stdout.strip(), got)
        except Exception as e:
            last_err = str(e)
    try:
        os.remove(tmp)
    except OSError:
        pass
    return False, last_err


def ensure_cloudflared():
    os.makedirs(TOOLS, exist_ok=True)
    if os.path.exists(CLOUDFLARED) and os.path.getsize(CLOUDFLARED) > 5_000_000:
        return
    print('Скачиваю cloudflared (около 56 МБ, один раз)...', flush=True)
    tmp = CLOUDFLARED + '.part'
    req = urllib.request.Request(CF_URL, headers={'User-Agent': 'Mozilla/5.0'})
    with urllib.request.urlopen(req, timeout=180) as r, open(tmp, 'wb') as f:
        shutil.copyfileobj(r, f, length=1024 * 512)
    os.replace(tmp, CLOUDFLARED)
    print('cloudflared скачан:', os.path.getsize(CLOUDFLARED), 'байт', flush=True)


def stop(status=None, quiet=False):
    st = status if status is not None else load_status()
    if not st:
        if not quiet:
            print('Запущенных процессов шаринга не найдено.')
        return
    for key in ('http_pid', 'tunnel_pid'):
        pid = st.get(key)
        if pid and pid_alive(pid):
            kill_pid(pid)
    try:
        os.remove(STATUS)
    except OSError:
        pass
    if not quiet:
        print('Шаринг остановлен.')


def start():
    if not os.path.exists(os.path.join(ROOT, 'index.html')):
        print('Нет index.html — сначала соберите сайт: python scripts\\build_site.py')
        sys.exit(1)
    os.makedirs(SHARE, exist_ok=True)

    old = load_status()
    if old and (pid_alive(old.get('http_pid')) or pid_alive(old.get('tunnel_pid'))):
        print('Останавливаю предыдущий шаринг...', flush=True)
        stop(old, quiet=True)

    # 1. copy the built page into a clean folder that is the only thing being served
    shutil.copyfile(os.path.join(ROOT, 'index.html'), os.path.join(SHARE, 'index.html'))
    html_size = os.path.getsize(os.path.join(SHARE, 'index.html'))

    # 2. local static server
    port = DEFAULT_PORT
    while port < DEFAULT_PORT + 30 and not port_free(port):
        port += 1
    if not port_free(port):
        print('Не удалось найти свободный порт.')
        sys.exit(1)
    http_out = open(HTTP_LOG, 'wb')
    http_err = open(os.path.join(SHARE, 'http.err.log'), 'wb')
    http_proc = subprocess.Popen(
        [sys.executable, '-m', 'http.server', str(port), '--bind', '0.0.0.0', '--directory', SHARE],
        stdout=http_out, stderr=http_err, stdin=subprocess.DEVNULL,
        creationflags=CREATE_FLAGS, close_fds=True,
    )
    http_out.close(); http_err.close()
    local = 'http://127.0.0.1:%d/' % port
    ok_local = False
    for _ in range(25):
        try:
            code, body = fetch(local + 'index.html', timeout=3)
            if code == 200 and len(body) == html_size:
                ok_local = True
                break
        except Exception:
            time.sleep(0.2)
    if not ok_local:
        kill_pid(http_proc.pid)
        print('Локальный сервер не поднялся — смотрите share\\http.err.log')
        sys.exit(1)

    lan_url = 'http://%s:%d/' % (lan_ip(), port)
    print('Локально:      %s' % local, flush=True)
    print('По Wi-Fi/сети: %s' % lan_url, flush=True)

    # 3. public quick tunnel
    try:
        ensure_cloudflared()
    except Exception as e:
        print('Не удалось скачать cloudflared: %s' % e, flush=True)
        print('Публичная ссылка недоступна; локальная по сети работает: %s' % lan_url)
        return
    for p in (TUNNEL_LOG, TUNNEL_ERR):
        try:
            os.remove(p)
        except OSError:
            pass
    t_out = open(TUNNEL_LOG, 'wb')
    t_err = open(TUNNEL_ERR, 'wb')
    tunnel_proc = subprocess.Popen(
        [CLOUDFLARED, 'tunnel', '--url', local, '--no-autoupdate', '--logfile', TUNNEL_LOG, '--loglevel', 'info'],
        stdout=t_out, stderr=t_err, stdin=subprocess.DEVNULL,
        creationflags=CREATE_FLAGS, close_fds=True,
    )
    t_out.close(); t_err.close()

    public_url = None
    deadline = time.time() + 75
    url_re = re.compile(r'https://[a-z0-9-]+\.trycloudflare\.com')
    while time.time() < deadline:
        if tunnel_proc.poll() is not None:
            break
        for path in (TUNNEL_LOG, TUNNEL_ERR):
            try:
                txt = open(path, encoding='utf-8', errors='replace').read()
            except OSError:
                continue
            m = url_re.search(txt)
            if m:
                public_url = m.group(0)
                break
        if public_url:
            break
        time.sleep(0.5)

    if not public_url:
        kill_pid(tunnel_proc.pid)
        print('Туннель не выдал ссылку за 75 секунд. Локальная ссылка по сети работает: %s' % lan_url, flush=True)
        print('Смотрите share\\cloudflared.log и share\\cloudflared.err.log')
        return

    # 4. verify the public URL actually serves the atlas through the tunnel
    verified, note = verify_public(public_url, html_size)

    st = {
        'port': port, 'local_url': local, 'lan_url': lan_url,
        'public_url': public_url, 'verified': verified, 'verified_note': note,
        'http_pid': http_proc.pid, 'tunnel_pid': tunnel_proc.pid,
        'started': time.strftime('%Y-%m-%d %H:%M:%S'), 'html_size': html_size,
    }
    with open(STATUS, 'w', encoding='utf-8') as f:
        json.dump(st, f, ensure_ascii=False, indent=2)

    print('')
    print('ПУБЛИЧНАЯ ССЫЛКА: %s' % public_url)
    if verified:
        print('Проверка через интернет: OK — страница открывается ' + note)
    else:
        print('Проверка через интернет: пока не подтвердилась: ' + note)
    print('Локальная сеть:   %s' % lan_url)
    print('')
    print('Ссылка живёт, пока запущены процессы на этом компьютере (не выключайте ПК / не закрывайте Python и cloudflared).')
    print('Остановить: python scripts\\share.py stop')


def status():
    st = load_status()
    if not st:
        print('Шаринг не запущен.')
        return
    http_ok = pid_alive(st.get('http_pid'))
    tun_ok = pid_alive(st.get('tunnel_pid'))
    print('Запущен с:', st.get('started'))
    print('Локальный сервер:', 'работает (PID %s)' % st.get('http_pid') if http_ok else 'ОСТАНОВЛЕН')
    print('Туннель:        ', 'работает (PID %s)' % st.get('tunnel_pid') if tun_ok else 'ОСТАНОВЛЕН')
    print('Публичная ссылка:', st.get('public_url'))
    print('По локальной сети:', st.get('lan_url'))
    print('Локально:', st.get('local_url'))
    if http_ok:
        try:
            code, body = fetch(st['local_url'] + 'index.html', timeout=4)
            print('Локальная проверка:', code, len(body), 'байт')
        except Exception as e:
            print('Локальная проверка не прошла:', e)
    if http_ok and tun_ok:
        size = st.get('html_size') or (os.path.getsize(os.path.join(SHARE, 'index.html')) if os.path.exists(os.path.join(SHARE, 'index.html')) else 0)
        ok, note = verify_public(st['public_url'], size)
        print('Публичная проверка:', ('OK — страница открывается через интернет ' + note) if ok else ('не прошла: ' + note))
        st['verified'] = ok; st['verified_note'] = note
        try:
            with open(STATUS, 'w', encoding='utf-8') as f:
                json.dump(st, f, ensure_ascii=False, indent=2)
        except OSError:
            pass


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'start'
    if cmd == 'start':
        start()
    elif cmd == 'stop':
        stop()
    elif cmd == 'status':
        status()
    else:
        print(__doc__)
