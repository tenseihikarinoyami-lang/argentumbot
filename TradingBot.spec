# -*- mode: python ; coding: utf-8 -*-

import os

block_cipher = None

# Lista de archivos de datos base
data_files = [
    ('config.json', '.'),
    ('trading_signals.db', '.')
]

# Añadir archivos de modelo y escalador solo si existen
if os.path.exists('trading_model.pkl'):
    data_files.append(('trading_model.pkl', '.'))
if os.path.exists('scaler.pkl'):
    data_files.append(('scaler.pkl', '.'))

a = Analysis(['main.py'],
             pathex=['c:\\Users\\usuario\\Documents\\2'],
             binaries=[],
             datas=data_files,
             hiddenimports=[
                'sklearn.ensemble',
                'sklearn.tree._utils',
                'sklearn.utils._cython_blas',
                'pandas._libs.tslibs.base'
             ],
             hookspath=[],
             runtime_hooks=[],
             excludes=[],
             win_no_prefer_redirects=False,
             win_private_assemblies=False,
             cipher=block_cipher,
             noarchive=False)
pyz = PYZ(a.pure, a.zipped_data,
             cipher=block_cipher)
exe = EXE(pyz,
          a.scripts,
          a.binaries,
          a.datas,
          [],
          name='TradingBot',
          debug=False,
          bootloader_ignore_signals=False,
          strip=False,
          upx=True,
          upx_exclude=[],
          runtime_tmpdir=None,
          console=True ) # 'True' para ver la consola, 'False' para ocultarla