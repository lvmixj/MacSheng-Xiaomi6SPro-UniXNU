import re

path = '/tmp/align/porting.toml'
lines = open(path, encoding='utf-8').read().split('\n')
out, i, resolved = [], 0, 0
while i < len(lines):
    if lines[i].startswith('<<<<<<<'):
        mid = next(j for j in range(i, len(lines)) if lines[j].startswith('======='))
        end = next(j for j in range(mid, len(lines)) if lines[j].startswith('>>>>>>>'))
        ours = '\n'.join(lines[i+1:mid])
        theirs = '\n'.join(lines[mid+1:end])
        m1 = re.match(r'(\s*findings\s*=\s*\[)(.*)(\]\s*)$', ours, re.S)
        m2 = re.match(r'(\s*findings\s*=\s*\[)(.*)(\]\s*)$', theirs, re.S)
        assert m1 and m2, 'not a findings array'
        eo = re.findall(r'"(?:[^"\\]|\\.)*"', m1.group(2))
        et = re.findall(r'"(?:[^"\\]|\\.)*"', m2.group(2))
        seen, merged = set(), []
        for e in eo + et:
            if e not in seen:
                seen.add(e); merged.append(e)
        out.append(m1.group(1) + ', '.join(merged) + ']')
        resolved += 1
        i = end + 1
    else:
        out.append(lines[i]); i += 1
open(path, 'w', encoding='utf-8').write('\n'.join(out))
print(f'解决冲突块: {resolved}')
