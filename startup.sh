#!/bin/bash
# Start command for Azure App Service (Linux, Python). Set it in
# Configuration > General settings > Startup Command as:  bash startup.sh
#
# server.py serves the whole app: one front end (the shell, web/rightcost.html and web/pages/) and the API.
# The earlier Streamlit screens, and the app setting RIGHTPRICE_UI=classic that started them alone, are retired
# (stage 4, 27 Nov 2026).
#
# The packages (4 Dec 2026; docs/AZURE_DEPLOY.md, "How a deploy works"): GitHub builds them into antenv/ beside this file
# when the app setting SCM_DO_BUILD_DURING_DEPLOYMENT is false; when it is true Azure builds them, and Azure's own start
# script has put its antenv on PYTHONPATH before this runs. Either way, an antenv here built for this Python goes first
# on PYTHONPATH (the way Azure's start script uses one; its bin/python is not used, it points at the builder's Python);
# with none, nothing changes and the app starts as before.
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$here" || exit 1          # Azure starts it in the app's folder already; a run by hand may not
py="python$(python -c 'import sys; print("%d.%d" % sys.version_info[:2])')"
if [ -d "$here/antenv/lib/$py/site-packages" ]; then
    export PYTHONPATH="$here/antenv/lib/$py/site-packages${PYTHONPATH:+:$PYTHONPATH}"
    echo "startup.sh: packages from $here/antenv ($py)"
elif [ -d "$here/antenv/lib" ]; then
    echo "startup.sh: antenv here was built for $(ls "$here/antenv/lib" | tr '\n' ' ')and this is $py: not used"
fi
python -c "import fastapi, uvicorn" 2>/dev/null || echo "startup.sh: fastapi or uvicorn missing (docs/AZURE_DEPLOY.md, 'How a deploy works')"
exec python -m uvicorn server:app --host 0.0.0.0 --port "${PORT:-8000}"
