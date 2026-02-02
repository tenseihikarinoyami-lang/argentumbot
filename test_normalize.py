import inspect
from data_interceptor import DataInterceptor

# Get class members
print("Checking DataInterceptor class...")
print(f"Is class: {inspect.isclass(DataInterceptor)}")

# List all attributes
all_members = inspect.getmembers(DataInterceptor)
print(f"\nTotal members: {len(all_members)}")

# Filter to find normalize
found = False
for name, obj in all_members:
    if 'normalize' in name.lower():
        print(f"Found: {name} = {type(obj)}")
        found = True

if not found:
    print("normalize_asset_name NOT found!")
    
# Try to call it anyway
try:
    result = DataInterceptor.normalize_asset_name("BRLUSD_otc")
    print(f"\n✓ Call succeeded: BRLUSD_otc -> {result}")
except AttributeError as e:
    print(f"\n✗ Call failed: {e}")
    
# Check source
import linecache
linecache.clearcache()
source_lines = inspect.getsourcelines(DataInterceptor)
print(f"\nClass has {len(source_lines[0])} lines of code")

# Look for normalize in the source
for i, line in enumerate(source_lines[0]):
    if 'normalize' in line.lower():
        print(f"  Line {source_lines[1] + i}: {line.rstrip()}")