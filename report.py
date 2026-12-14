"""Run the assessment and display its stdout in a local HTML report."""
from pathlib import Path
from html import escape
import subprocess
import sys

run = subprocess.run([sys.executable, 'assess.py'], capture_output=True, text=True)
print(run.stdout, end='')
if run.returncode:
    sys.exit(run.stderr or 'Assessment failed')
Path('.x9/report.html').write_text("""<!doctype html><meta charset="utf-8">
<title>AeroVantage X9 | Assessment</title>
<style>
body{background:#101c2c;color:#dfeaf4;font:16px/1.45 monospace;padding:22px 38px}
h1{font:600 26px sans-serif;color:white}
pre{white-space:pre-wrap} b{color:#63e6be} small{color:#9bbbd2}
</style><small>AEROVANTAGE X9 &nbsp; / &nbsp; LOCAL RETRIEVAL</small>
<h1>Manual assistant &nbsp; · &nbsp; Assessment results</h1>
<pre>$ python assess.py\n\n""" + escape(run.stdout).replace('PASS','<b>PASS</b>') + '</pre>')
