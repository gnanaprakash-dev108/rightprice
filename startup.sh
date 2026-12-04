#!/bin/bash
# Start command for Azure App Service (Linux, Python). Set it in
# Configuration > General settings > Startup Command as:  bash startup.sh
#
# server.py serves the whole app: one front end (the shell, web/rightcost.html and web/pages/) and the API.
# The earlier Streamlit screens, and the app setting RIGHTPRICE_UI=classic that started them alone, are retired
# (stage 4, 27 Nov 2026).
#
# The packages (4 Dec 2026; docs/AZURE_DEPLOY.md, "How a deploy works"). When the app setting SCM_DO_BUILD_DURING_DEPLOYMENT
# is false, GitHub builds them and ships them as one archive, antenv.tar.gz, beside this file: it is unpacked once to the
# machine's own disk (/tmp/rightprice-antenv-<build>, as Azure's own build is unpacked to /tmp), not run from the slow network
# share /home/site/wwwroot, and its site-packages go first on PYTHONPATH (the way Azure's start script uses a virtual
# environment). When the setting is true, Azure builds them and its start script has put them on PYTHONPATH before this
# runs: there is no archive and nothing here changes. (An antenv/ folder beside this file is used the same way.)
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$here" || exit 1          # Azure starts it in the app's folder already; a run by hand may not
py="python$(python -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
site=""
if [ -f "$here/antenv.tar.gz" ]; then
    build="$(tr -cd 'A-Za-z0-9._-' < "$here/BUILD" 2>/dev/null | head -c 64)"
    [ -n "$build" ] || build="$(stat -c '%s-%Y' "$here/antenv.tar.gz")"
    dest="${RIGHTPRICE_ANTENV_ROOT:-/tmp}/rightprice-antenv-$build"
    if [ ! -f "$dest/.complete" ]; then
        start=$(date +%s)
        rm -rf "$dest" "$dest.partial" && mkdir -p "$dest.partial"
        if tar -xzf "$here/antenv.tar.gz" -C "$dest.partial" && touch "$dest.partial/.complete" && mv "$dest.partial" "$dest"; then
            echo "startup.sh: antenv.tar.gz unpacked to $dest in $(( $(date +%s) - start )) s"
            for old in "${RIGHTPRICE_ANTENV_ROOT:-/tmp}"/rightprice-antenv-*; do [ "$old" = "$dest" ] || rm -rf "$old"; done
        else
            echo "startup.sh: could not unpack antenv.tar.gz to $dest (disk full?)"
            rm -rf "$dest.partial"
        fi
    fi
    [ -d "$dest/antenv/lib/$py/site-packages" ] && site="$dest/antenv/lib/$py/site-packages"
fi
if [ -z "$site" ] && [ -d "$here/antenv/lib/$py/site-packages" ]; then
    site="$here/antenv/lib/$py/site-packages"
fi
if [ -n "$site" ]; then
    export PYTHONPATH="$site${PYTHONPATH:+:$PYTHONPATH}"
    echo "startup.sh: packages from $site"
elif [ -f "$here/antenv.tar.gz" ] || [ -d "$here/antenv/lib" ]; then
    echo "startup.sh: the packages shipped here are not for $py: not used"
fi
python -c "import fastapi, uvicorn" 2>/dev/null || echo "startup.sh: fastapi or uvicorn missing (docs/AZURE_DEPLOY.md, 'How a deploy works')"
exec python -m uvicorn server:app --host 0.0.0.0 --port "${PORT:-8000}"
