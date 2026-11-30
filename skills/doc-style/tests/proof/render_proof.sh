#!/bin/sh
# Rebuild the mockup's content as .docx and .html, render both, measure them against each other and
# against the mockup's CSS, and write side-by-side.png next to this script.
#   sh tests/proof/render_proof.sh [path/to/06-long-read-eb-garamond.png path/to/06-long-read-eb-garamond.html]
# Renderers: LibreOffice for the .docx (FONTCONFIG_FILE is needed, or headless LibreOffice does not see
# ~/Library/Fonts and falls back to Linux Libertine), headless Chrome for the .html, poppler for the PNGs.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); SK=$(cd "$HERE/../.." && pwd)
MOCK_PNG=${1:-$SK/../doc-style-mockups/06-long-read-eb-garamond.png}; MOCK_HTML=${2:-${MOCK_PNG%.png}.html}
if [ ! -f "$MOCK_PNG" ]; then
  echo "FAIL: MOCK_PNG not found: $MOCK_PNG" >&2
  echo "Usage: sh tests/proof/render_proof.sh /path/to/06-long-read-eb-garamond.png [/path/to/06-long-read-eb-garamond.html]" >&2
  exit 1
fi
if [ ! -f "$MOCK_HTML" ]; then
  echo "FAIL: MOCK_HTML not found: $MOCK_HTML" >&2
  exit 1
fi
OUT=${TMPDIR:-/tmp}/doc-style-proof; rm -rf "$OUT"; mkdir -p "$OUT"; cd "$OUT"
CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
python3 "$SK/build_docx.py" "$HERE/mockup-content.md" long-read.docx
python3 "$SK/build_html.py" "$HERE/mockup-content.md" long-read.html
FONTCONFIG_FILE=${FONTCONFIG_FILE:-/opt/homebrew/etc/fonts/fonts.conf} soffice --headless --convert-to pdf --outdir . long-read.docx >/dev/null 2>&1
"$CHROME" --headless=new --disable-gpu --no-pdf-header-footer --virtual-time-budget=8000 --user-data-dir="$OUT/chrome" --print-to-pdf="$OUT/long-read-html.pdf" "file://$OUT/long-read.html" >/dev/null 2>&1
echo "fonts in the .docx render:"; pdffonts long-read.pdf | tail -n +3 | awk '{print "  " $1}' | sort -u
pdffonts long-read.pdf | tail -n +3 | grep -vq EBGaramond && { echo "FAIL: a font other than EB Garamond was embedded"; exit 1; }
echo; echo ".docx (LibreOffice) against .html (Chrome):"
uv run -q --with pymupdf python3 "$HERE/compare.py" long-read.pdf long-read-html.pdf
echo; echo "mockup CSS against the page's CSS:"
python3 "$HERE/compare.py" --css "$MOCK_HTML" long-read.html
# The mockup shows a Letter page at 1.2 x 96 px per inch, cut off below the content, at (110, 73) on a 1200 px grey canvas.
H=$(magick identify -format %h "$MOCK_PNG"); PAGE=$((H - 73 - 59))
for n in long-read long-read-html; do
  pdftoppm -r 115.2 -png -f 1 -l 1 $n.pdf $n
  magick -size 1200x$H xc:'#E6E6E3' \( $n-1.png -crop 979x$PAGE+0+0 +repage \) -geometry +110+73 -composite $n-panel.png
done
label() { magick "$1" -gravity North -background white -splice 0x56 -font Helvetica -pointsize 22 -fill '#141414' -annotate +0+16 "$2" "$3"; }
label "$MOCK_PNG" "Mockup 06 (1 in margins, italic intro line)" a.png
label long-read-panel.png "build_docx.py output, rendered by LibreOffice (1.25 in margins, no intro)" b.png
label long-read-html-panel.png "build_html.py output, rendered by Chrome (1.25 in margins, no intro)" c.png
magick a.png b.png +append "$HERE/side-by-side.png"
magick a.png b.png c.png +append "$HERE/side-by-side-with-html.png"
echo; echo "wrote $HERE/side-by-side.png and side-by-side-with-html.png"
