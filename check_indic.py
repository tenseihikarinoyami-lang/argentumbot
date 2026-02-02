import py_compile
try:
    py_compile.compile('indicators_optimizer.py', doraise=True)
    print('[OK] indicators_optimizer.py')
except Exception as e:
    print(f'[ERROR] {e}')
