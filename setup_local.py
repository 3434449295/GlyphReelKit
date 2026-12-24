"""Bootstrap only inside this checkout. No global installs."""
import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

root = Path(__file__).resolve().parent
os.chdir(root)
p = argparse.ArgumentParser()
p.add_argument('--skip-model', action='store_true')
args = p.parse_args()
if sys.platform != 'win32' or not (3, 11) <= sys.version_info[:2] <= (3, 12):
    p.error('Use Windows x64 and Python 3.11/3.12')
npm = shutil.which('npm.cmd')
node = shutil.which('node')
if not npm or not node or tuple(map(int, subprocess.check_output(
        [node, '-v'], text=True).strip()[1:].split('.'))) < (22, 19, 0):
    p.error('Install Node 22.19+ with npm.')
py = root / '.venv/Scripts/python.exe'
if not py.exists():
    subprocess.run([sys.executable, '-m', 'venv', '.venv'], check=True)
subprocess.run([py, '-m', 'pip', 'install', '-r', 'requirements.txt'], check=True)
subprocess.run([npm, 'ci', '--prefer-offline', '--no-audit', '--no-fund'], check=True)
for command in (['doctor'] if args.skip_model else ['fetch', 'doctor']):
    subprocess.run([py, '-X', 'utf8', '-m', 'reel', command], check=True)
