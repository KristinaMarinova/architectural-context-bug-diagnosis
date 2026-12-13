"""Evaluate Top-1 localization against the pre-fix side of SWE-bench patches."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path
from urllib.request import urlopen

from datasets import Dataset, load_dataset

from src.cases.load_case import DATASET_REVISION
from src.cases.repo_snapshot import REPOS
from src.maps.extract_structure import create_parser, extract_definitions, read_source
from src.run_paths import CONDITIONS, PROJECT_ROOT, REPETITIONS, get_diagnosis_path


def first_suspect(text):
    """Parse the first ranked candidate without seeing the reference targets."""
    parts = re.split(r'(?m)^[ \t]*\**1[.)]\s*', text, maxsplit=1)
    block = parts[-1]
    block = re.split(r'(?m)^\s*\**2[.)]\s|^\s*\*\*Supporting evidence', block)[0]
    path = re.search(r'(?<![\w/])(?:/repo/|\./)?((?:[\w.-]+/)*[\w.-]+\.py)\b', block)
    if not path:
        shared = re.search(r'(?i)all in [\x60]*(\S+\.py)\b', parts[0] if len(parts) == 2 else '')
        if shared:
            return first_suspect(shared[1] + ' ' + block)
        return None, None, block[:180]
    tail = block[path.end():].split('\n')[0][:150]
    for token in re.finditer(r'([A-Za-z_]\w*(?:\.[A-Za-z_]\w*)*)(?:\(\))?', tail):
        prefix = tail[:token.start()]
        if token[1][0].isupper() and '.' not in token[1]:
            continue
        if ('.' in token[1] or token[0].endswith('()') or prefix.endswith(('::', chr(96)))
                or (not prefix.strip(' ,:—*-') and token[1] not in {'root', 'primary', 'lines', 'line'})):
            name = token[1]
            nested = re.match(r"[\x60’'s /]*(?:its|inner|nested)(?: inner)? \x60(\w+)(?:\(\))?\x60",
                              tail[token.end():])
            if nested:
                name += '.' + nested[1]
            return path[1], name, block[:180]
    return path[1], None, block[:180]


def changed_lines(diff, source):
    """Yield deleted old lines and insertion boundaries, checking patch context."""
    old = None
    removed = False
    lines = diff.splitlines()
    for idx, line in enumerate(lines):
        if line.startswith('@@ '):
            start, count = re.match(r'@@ -(\d+)(?:,(\d+))? ', line).groups()
            old = int(start) + (count == '0')
            context = []
            for part in lines[idx + 1:]:
                if part.startswith('@@ '):
                    break
                if part.startswith((' ', '-')):
                    context.append(part[1:])
            if context != source[old-1:old-1+len(context)]:
                starts = [i+1 for i, s in enumerate(source)
                          if s == context[0] and source[i:i+len(context)] == context]
                if len(starts) != 1:
                    raise ValueError('Ambiguous or missing patch context')
                old = starts[0]
            removed = False
        elif old is not None and line.startswith((' ', '-')):
            if source[old - 1] != line[1:]:
                raise ValueError(f'Patch mismatch at line {old}')
            removed = line.startswith('-')
            if removed:
                yield old, False
            old += 1
        elif old is not None and line.startswith('+') and not removed:
            yield old, True


def targets(diff, source):
    """Map edits to innermost functions. Insertions must fall inside a span."""
    root = create_parser().parse(source).root_node
    if root.has_error:
        raise ValueError('Invalid pre-fix syntax tree')
    defs = [d for d in extract_definitions(root, source) if d['kind'] == 'function']
    names = set()
    outside = False
    for line, insertion in changed_lines(diff, source.decode().splitlines()):
        matches = [d for d in defs if d['start_line'] + insertion <= line <= d['end_line']]
        if matches:
            names.add(max(matches, key=lambda d: d['start_line'])['qualified_name'])
        else:
            outside = True
    return dict(functions=sorted(names), outside_function=outside,
                symbols=sorted({d['qualified_name'] for d in defs}))


def pre_fix(case, path, download):
    """Read a snapshot file or cache it from the exact pre-fix commit."""
    commit, repo = case['base_commit'], case['repo']
    if Path(path).is_absolute() or '..' in Path(path).parts:
        raise ValueError(path)
    local = REPOS / f"{repo.split('/')[-1]}-{commit}" / path
    if local.is_file():
        return read_source(local)
    cache = PROJECT_ROOT / 'data/localization' / commit / path
    if not cache.exists() and download:
        with urlopen(f'https://raw.githubusercontent.com/{repo}/{commit}/{path}', timeout=30) as response:
            data = response.read()
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_bytes(data)
    return read_source(cache)


def score(path, name, gold):
    """Match exact paths and unambiguous qualified-name suffixes within that file."""
    file_hit = path in gold if path else None
    if not any(item['functions'] for item in gold.values()) or file_hit is None:
        return file_hit, None
    if not file_hit:
        return False, False
    if not name:
        return True, False
    matches = [s for s in gold[path]['symbols'] if s == name or s.endswith('.' + name)]
    if len(matches) > 1:
        return True, False
    return True, bool(matches and matches[0] in gold[path]['functions'])


def evaluate(case, download):
    """Read six attempts and preserve unmatched and missing predictions for audit."""
    cid = case['instance_id']
    gold = {}
    for diff in re.split(r'(?m)^diff --git ', case['patch']):
        header = re.search(r'(?m)^--- a/(.+\.py)$', diff)
        if header:
            path = header[1]
            gold[path] = targets(diff, pre_fix(case, path, download))
    if not gold:
        raise ValueError(f'No existing Python file in {cid}')
    rows = []
    for condition in CONDITIONS:
        for rep in REPETITIONS:
            info = json.loads(get_diagnosis_path(cid, condition, rep).read_text())['info']
            path = name = excerpt = None
            if info['exit_status'] == 'Submitted':
                path, name, excerpt = first_suspect(info['submission'])
            file_hit, function_hit = score(path, name, gold)
            rows.append(dict(output_id=f'{cid}/{condition}/run-{rep}', condition=condition,
                             status=info['exit_status'], file=path, function=name,
                             file_hit=file_hit, function_hit=function_hit, excerpt=excerpt))
    for item in gold.values():
        del item['symbols']
    return dict(gold=gold, runs=rows)


def main():
    """Save localization results for the fixed case list without model calls."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--arrow', type=Path, help='Local test split of the pinned revision')
    parser.add_argument('--download', action='store_true', help='Fetch missing pre-fix files')
    parser.add_argument('--output', type=Path, default=PROJECT_ROOT / 'data/localization-results.json')
    args = parser.parse_args()
    dataset = Dataset.from_file(str(args.arrow)) if args.arrow else load_dataset(
        'SWE-bench/SWE-bench_Verified', revision=DATASET_REVISION, split='test')
    cases = json.loads((PROJECT_ROOT / 'docs/evaluation/cases.json').read_text())
    ids = {case['instance_id'] for case in cases}
    results = {c['instance_id']: evaluate(c, args.download) for c in dataset if c['instance_id'] in ids}
    if set(results) != ids:
        raise ValueError('Missing benchmark cases')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, indent=2) + '\n')
    for condition in CONDITIONS:
        rows = [r for case in results.values() for r in case['runs'] if r['condition'] == condition]
        print(condition, len(rows), 'attempts')
        for key in ('file_hit', 'function_hit'):
            print(key, Counter(r[key] for r in rows if r['status'] == 'Submitted'))


if __name__ == '__main__':
    main()
