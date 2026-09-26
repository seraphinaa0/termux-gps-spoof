import urllib.request
import lzma
import os
import subprocess

url = 'https://github.com/frida/frida/releases/download/17.19.0/frida-server-17.19.0-android-x86_64.xz'
local_xz = 'frida-server.xz'
local_bin = 'frida-server'

if not os.path.exists(local_bin):
    if not os.path.exists(local_xz):
        print('Downloading frida-server...')
        urllib.request.urlretrieve(url, local_xz)
    print('Extracting...')
    with lzma.open(local_xz) as f_in, open(local_bin, 'wb') as f_out:
        f_out.write(f_in.read())

print('Pushing to LDPlayer...')
adb = r'C:\LDPlayer\LDPlayer9\adb.exe'
subprocess.run([adb, 'connect', '127.0.0.1:5555'], check=True)
subprocess.run([adb, '-s', '127.0.0.1:5555', 'push', local_bin, '/data/local/tmp/frida-server'], check=True)
subprocess.run([adb, '-s', '127.0.0.1:5555', 'shell', 'su -c "chmod 755 /data/local/tmp/frida-server"'], check=True)
print('SUCCESS: frida-server deployed!')
