set positional-arguments

_default:
    @just --list

[doc('detect and download the latest upstream FreeDict release')]
sync *args:
    @bash scripts/sync.sh "$@"

[doc('build FreeDict Tabfiles and/or distribution formats')]
gen *args:
    @bash scripts/gen.sh "$@"

[doc('run static checks and FreeDict content checks')]
check:
    @mise exec -- hk check --all
    @uv run --no-project scripts/check_freedict.py
