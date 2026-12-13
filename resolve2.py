import re, sys

path = '/tmp/align/porting.toml'
lines = open(path, encoding='utf-8').read().split('\n')
out, i, log = [], 0, []

while i < len(lines):
    if lines[i].startswith('<<<<<<<'):
        mid = next(j for j in range(i, len(lines)) if lines[j].startswith('======='))
        end = next(j for j in range(mid, len(lines)) if lines[j].startswith('>>>>>>>'))
        ours = lines[i+1:mid]
        theirs = lines[mid+1:end]
        o, t = '\n'.join(ours), '\n'.join(theirs)

        m1 = re.match(r'^(\s*findings\s*=\s*\[)(.*)(\]\s*)$', o, re.S)
        m2 = re.match(r'^(\s*findings\s*=\s*\[)(.*)(\]\s*)$', t, re.S)
        if m1 and m2:
            eo = re.findall(r'"(?:[^"\\]|\\.)*"', m1.group(2))
            et = re.findall(r'"(?:[^"\\]|\\.)*"', m2.group(2))
            seen, merged = set(), []
            for e in eo + et:
                if e not in seen:
                    seen.add(e); merged.append(e)
            out.append(m1.group(1) + ', '.join(merged) + ']')
            log.append(f'块@行{i+1}: findings 数组并集 {len(eo)}+{len(et)} -> {len(merged)} 条')
        elif '[[area.evidence]]' in o and '[[area.evidence]]' not in t:
            out.extend(ours)
            out.append('')
            out.append('[[area.evidence]]')
            out.extend(theirs)
            log.append(f'块@行{i+1}: evidence 追加 ours({len(ours)}行) + theirs({len(theirs)}行)')
        else:
            print(f'!! 块@行{i+1} 需人工处理'); print(o); print('---'); print(t); sys.exit(1)
        i = end + 1
    else:
        out.append(lines[i]); i += 1

open(path, 'w', encoding='utf-8').write('\n'.join(out))
for l in log: print(' ', l)
