#!/usr/bin/env python3
"""Prueba que la ruta del dashboard funciona"""

import os
from flask import Flask

app = Flask(__name__)

def resource_path(path):
    return os.path.join('.', path)

@app.route('/dashboard_history.html')
def test_dashboard():
    path = resource_path('dashboard_history.html')
    print(f'Path: {path}')
    print(f'Exists: {os.path.exists(path)}')
    if os.path.exists(path):
        with open(path, 'r', encoding='utf-8') as f:
            content = f.read()
            print(f'File loaded: {len(content)} bytes')
            return content
    return 'Not found', 404

if __name__ == '__main__':
    with app.test_client() as client:
        response = client.get('/dashboard_history.html')
        print(f'\n[RESULT]')
        print(f'Status Code: {response.status_code}')
        print(f'Content Size: {len(response.data)} bytes')
        if response.status_code == 200:
            print('[OK] Dashboard route works!')
        else:
            print('[ERROR] Dashboard route failed!')
