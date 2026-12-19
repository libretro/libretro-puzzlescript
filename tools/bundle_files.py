'''
Bundle any number of files into one generated C include header.

The output is byte-for-byte what `xxd -i <source>` prints for each source,
concatenated, but it is produced in pure Python so xxd is not needed.

Two modes:

  bundle_files.py --out OUT [--inpath DIR] SOURCE...
      Used by BUILD.gn. Each SOURCE is a path relative to DIR (or the
      current directory) and the array names come from that path, exactly
      like xxd. A SOURCE may also be written NAME=FILE to read FILE but name
      the arrays as if xxd had been given NAME.

  bundle_files.py --update-precompiled [--puzzlescript DIR] ...
      Regenerate src/precompiled_bundled.h (used by the Makefile build) from
      the data/PuzzleScript and data/PuzzleScriptPlus submodules, data/custom
      and tools/font.js, with the symbol names src/gameloop.cpp expects.
'''

import argparse
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Files bundled from each engine (data/<engine>/src/js/<name>.js).
# PuzzleScript only files are skipped for engines that don't have them.
ENGINE_FILES = [
    'bitvec',
    'colors',
    'compiler',
    'debug',
    'debug_off',
    'engine',
    'font',
    'globalVariables',
    'graphics',
    'inputoutput',
    'level',
    'parser',
    'riffwave',
    'rng',
    'sfxr',
    'storagewrapper',
]
OPTIONAL_ENGINE_FILES = {'bitvec', 'level'}

CUSTOM_FILES = [
    'antialias',
    'main',
    'overload',
    'postsetup',
    'setup',
]
# Optional so headers from older trees (without these files) can be rebuilt.
OPTIONAL_CUSTOM_FILES = {'antialias'}


def xxd_name(path):
    '''Array name xxd -i derives from the path it was given.'''
    name = ''.join(c if c.isascii() and c.isalnum() else '_' for c in path)
    if path[:1].isdigit():
        name = '__' + name
    return name


def xxd_i(data, path):
    '''Return the output of `xxd -i path` for file contents data.'''
    name = xxd_name(path)
    out = ['unsigned char %s[] = {\n' % name]
    for i in range(0, len(data), 12):
        line = ', '.join('0x%02x' % b for b in data[i:i + 12])
        out.append('  ' + line + (',\n' if i + 12 < len(data) else '\n'))
    out.append('};\n')
    out.append('unsigned int %s_len = %d;\n' % (name, len(data)))
    return ''.join(out).encode('ascii')


def bundle(entries):
    '''entries: list of (xxd path, file to read).'''
    out = bytes()
    for name, path in entries:
        with open(path, 'rb') as f:
            out += xxd_i(f.read(), name)
    return out


def precompiled_entries(args):
    # Names mirror the gn build: run from out/, font generated into gen/.
    entries = [('gen/custom/font.js', args.font)]
    for f in CUSTOM_FILES:
        path = os.path.join(args.custom, f + '.js')
        if f in OPTIONAL_CUSTOM_FILES and not os.path.exists(path):
            continue
        entries.append(('../data/custom/%s.js' % f, path))
    for engine, d in (('PuzzleScript', args.puzzlescript),
                      ('PuzzleScriptPlus', args.puzzlescriptplus)):
        for f in ENGINE_FILES:
            path = os.path.join(d, 'src', 'js', f + '.js')
            if f in OPTIONAL_ENGINE_FILES and not os.path.exists(path):
                continue
            entries.append(('../data/%s/src/js/%s.js' % (engine, f), path))
    return entries


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Bundle sources into one generated output C header file')
    parser.add_argument('--inpath')
    parser.add_argument('--out')
    parser.add_argument('--update-precompiled', action='store_true',
                        help='write src/precompiled_bundled.h (or --out) from the submodules')
    parser.add_argument('--puzzlescript', default=os.path.join(ROOT, 'data', 'PuzzleScript'))
    parser.add_argument('--puzzlescriptplus', default=os.path.join(ROOT, 'data', 'PuzzleScriptPlus'))
    parser.add_argument('--custom', default=os.path.join(ROOT, 'data', 'custom'))
    parser.add_argument('--font', default=os.path.join(ROOT, 'tools', 'font.js'))
    parser.add_argument('sources', nargs='*')
    args = parser.parse_args()

    if args.update_precompiled:
        out_path = args.out or os.path.join(ROOT, 'src', 'precompiled_bundled.h')
        entries = precompiled_entries(args)
    else:
        if not args.out or not args.sources:
            parser.error('--out and at least one source are required')
        out_path = os.path.abspath(args.out)
        if args.inpath:
            os.chdir(args.inpath)
        entries = [tuple(s.split('=', 1)) if '=' in s else (s, s) for s in args.sources]

    data = bundle(entries)
    with open(out_path, 'wb') as fout:
        fout.write(data)
    if args.update_precompiled:
        print('Wrote %d arrays to %s' % (len(entries), out_path), file=sys.stderr)
