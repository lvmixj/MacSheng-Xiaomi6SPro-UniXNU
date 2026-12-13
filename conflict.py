import json, re, sys

lines = open('/tmp/align/porting.toml', encoding='utf-8').read().split('\n')
blocks = []
i = 0
while i < len(lines):
    if lines[i].startswith('<<<<<<<'):
        start = i
        mid = next(j for j in range(i, len(lines)) if lines[j].startswith('======='))
        end = next(j for j in range(mid, len(lines)) if lines[j].startswith('>>>>>>>'))
        blocks.append((start+1, lines[start+1:mid], lines[mid+1:end]))
        i = end
    i += 1

print(f"冲突块数: {len(blocks)}")
for n, (ln, ours, theirs) in enumerate(blocks, 1):
    print(f"\n===== 块 {n}  起始行 {ln}  ours={len(ours)}行 theirs={len(theirs)}行 =====")
    o = '\n'.join(ours); t = '\n'.join(theirs)
    # 提取数组元素
    def elems(s):
        m = re.search(r'findings\s*=\s*\[(.*)\]\s*$', s, re.S)
        if not m: return None
        body = m.group(1)
        return re.findall(r'"((?:[^"\\]|\\.)*)"', body)
    eo, et = elems(o), elems(t)
    if eo is None or et is None:
        print("  非 findings 数组，需人工看")
        continue
    so, st_ = set(eo), set(et)
    print(f"  ours {len(eo)} 条 / theirs {len(et)} 条")
    only_o = [x for x in eo if x not in st_]
    only_t = [x for x in et if x not in so]
    print(f"  只在 ours 有的 {len(only_o)} 条:")
    for x in only_o: print("    - " + x[:150])
    print(f"  只在 theirs(上游) 有的 {len(only_t)} 条:")
    for x in only_t: print("    + " + x[:150])
