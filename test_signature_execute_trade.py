from inspect import signature
import importlib
m = importlib.import_module('trade_executor_auto_mode')
print(signature(m.AutoModeTradeExecutor.execute_trade))
