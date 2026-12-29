#!/usr/bin/python3
# SPDX-License-Identifier: BSD-2-Clause-Patent
"""bison for Mesa's two grammars on a Mac that has only Apple's bison 2.3 (tools/build-mac puts this in front of it as "bison").

Mesa's vtn_asm.y and ir3_parser.y are bison 2.3's but for two spellings, and Meson adds warning options that 2.3 does not know:
  %code requires { ... }        is %{ ... %} here, and is put in front of the header that --defines names, where bison 3 has it
  %define parse.error verbose   is %error-verbose
and bison 3 declares yyparse() in that header, which is added. Anything else goes to /usr/bin/bison as it is."""
import os
import re
import subprocess
import sys

REAL = '/usr/bin/bison'


def main():
    grammars = [a for a in sys.argv[1:] if a.endswith('.y')]
    if len(grammars) != 1:
        os.execv(REAL, [REAL, *sys.argv[1:]])
    text, block = open(grammars[0]).read(), ''
    if found := re.search(r'%code requires \{', text):
        depth, end = 1, found.end()
        while depth:
            depth += {'{': 1, '}': -1}.get(text[end], 0)
            end += 1
        # Once in a file that has both the grammar's own copy and the header.
        guard = re.sub(r'\W', '_', os.path.basename(grammars[0])).upper() + '_REQUIRES'
        block = f'\n#ifndef {guard}\n#define {guard}\n{text[found.end():end - 1]}\n#endif\n'
        text = text[:found.start()] + '%{' + block + '%}' + text[end:]
    text = text.replace('%define parse.error verbose', '%error-verbose')
    options = {a.split('=', 1)[0]: a.split('=', 1)[1] for a in sys.argv[1:] if a.startswith('--') and '=' in a}
    copy = options['--output'] + '.y'
    with open(copy, 'w') as file:
        file.write(text)
    kept = [copy if a == grammars[0] else a for a in sys.argv[1:] if not a.startswith('-W')]
    if status := subprocess.run([REAL, *kept]).returncode:
        return status
    # Its skeleton says in a comment that one case goes on into the next, which Mesa's -Werror=implicit-fallthrough does not read.
    parser = open(options['--output']).read()
    with open(options['--output'], 'w') as file:
        file.write(re.sub(r'/\* Fall through\.  \*/(\s*(?:default:|case ))', r'__attribute__((fallthrough));\1', parser))
    if '--defines' in options:
        # bison 3 also declares the parser there. Neither grammar gives it parameters.
        header = open(options['--defines']).read()
        with open(options['--defines'], 'w') as file:
            file.write(f'{block}\n{header}\nint {options.get("--name-prefix", "yy")}parse(void);\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
