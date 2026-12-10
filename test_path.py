import sys

for path in sys.path:
    print(path)

try:
    import odoo
    print(f"Location: {odoo.__file__}")
except ImportError as e:
    print(f"\n Error during Odoo import")