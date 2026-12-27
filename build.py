#!/usr/bin/env python3
"""Builds Messy Room Sort from version.json.

  python3 build.py game   writes and signs game-N.html (small updates and quiet fixes)
  python3 build.py apk    does that, then builds MessyRoomSort.apk too (when anything in app/ changes)

Needs Java, openssl and, on Debian/Ubuntu, these packages:
  libandroid-23-java dalvik-exchange aapt apksigner zipalign
and the private key folder (messy-room-sort.jks and README.txt) in $KEY, ../key by default.
"""
import base64, glob, json, os, re, shutil, subprocess, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
KEY = os.environ.get('KEY', '../key')
JAR = os.environ.get('ANDROID_JAR', '/usr/lib/android-sdk/platforms/android-23/android.jar')
v = json.load(open('version.json')); n = v['game']
env = {**os.environ, 'PW': re.search(r'^Password: (.+)$', open(f'{KEY}/README.txt').read(), re.M).group(1)}
def run(*a, **k): subprocess.run(a, check=True, stdout=subprocess.DEVNULL, env=env, **k)

def game():
    s = open('game/index.html').read()
    font = base64.b64encode(open('game/baloo2.woff2', 'rb').read()).decode()
    s, c = re.subn(r'<link rel="stylesheet" href="https://fonts[^>]*>', "<style>@font-face{font-family:'Baloo 2';src:url(data:font/woff2;base64," + font + ") format('woff2');font-weight:400 800}</style>", s)
    assert c == 1, 'font link not found'
    extra = open('game/app-only.html').read().replace('@VERSION@', v['name'])
    assert s.count('</body>') == 1
    s = s.replace('</body>', extra + f'<!--game:{n}-->\n</body>')
    for old in glob.glob('game-*.html') + glob.glob('game-*.sig'): os.remove(old)
    open(f'game-{n}.html', 'w', newline='\n').write(s)
    pem = subprocess.run(['openssl', 'pkcs12', '-in', f'{KEY}/messy-room-sort.jks', '-nocerts', '-nodes', '-passin', 'env:PW'], check=True, capture_output=True, env=env).stdout
    r, w = os.pipe(); os.write(w, pem); os.close(w)
    run('openssl', 'dgst', '-sha256', '-sign', f'/dev/fd/{r}', '-out', f'game-{n}.sig', f'game-{n}.html', pass_fds=[r])

def apk():
    shutil.rmtree('build', ignore_errors=True); os.makedirs('build/classes'); os.makedirs('build/assets')
    run('javac', '-nowarn', '-Xlint:-options', '-source', '8', '-target', '8', '-bootclasspath', JAR, '-d', 'build/classes', *glob.glob('app/java/**/*.java', recursive=True))
    run('dalvik-exchange', '--dex', '--min-sdk-version=24', '--output=build/classes.dex', 'build/classes')
    shutil.copy(f'game-{n}.html', 'build/assets/index.html'); shutil.copy('game/font-license.txt', 'build/assets/')
    open('build/assets/game.txt', 'w').write(str(n))
    run('aapt', 'package', '-f', '-M', 'app/AndroidManifest.xml', '-S', 'app/res', '-A', 'build/assets', '-I', JAR, '-0', 'arsc',
        '--min-sdk-version', '24', '--target-sdk-version', '34', '--version-code', str(v['code']), '--version-name', v['name'], '-F', 'build/un.apk')
    run('aapt', 'add', 'un.apk', 'classes.dex', cwd='build')
    run('zipalign', '-f', '-p', '4', 'build/un.apk', 'build/al.apk')
    run('apksigner', 'sign', '--ks', f'{KEY}/messy-room-sort.jks', '--ks-key-alias', 'messy', '--ks-pass', 'env:PW', '--v4-signing-enabled', 'false', '--out', 'MessyRoomSort.apk', 'build/al.apk')

game()
if sys.argv[1:] == ['apk']: apk()
print('Built game', n, 'version', v['name'])
