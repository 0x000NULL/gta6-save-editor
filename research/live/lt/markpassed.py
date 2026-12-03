# Tell the driver a chain node was passed outside its own lines.   python -I markpassed.py <state.json> <NODE hex> [code]
import json, sys
p = sys.argv[1]; S = json.load(open(p)); S['passed'][sys.argv[2].upper()] = int(sys.argv[3]) if len(sys.argv) > 3 else 0
json.dump(S, open(p, 'w')); print('marked', sys.argv[2].upper())
