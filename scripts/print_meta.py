import json, sys
sys.stdout.reconfigure(encoding='utf-8')
c = json.load(open('data/processed/cartels.json', encoding='utf-8'))
for m in c['meta']:
    print(m['id'], '|', m['abbr'], '|', m['name'], '|', m['full'], '|', m['from'], m['to'])
    print('   summary:', m['summary'][:140])
    print('   leaders:', m['leaders'][:140])
    print('   areas:', m['areas'][:140])
