#!/bin/sh
cd "$(dirname "$0")" || exit 1
for i in 1 2 3; do pdflatex -interaction=nonstopmode -halt-on-error Anemometro_v2.tex > out.txt || { grep -n -A6 '^!' out.txt; exit 1; }; done
grep -nE "Overfull|undefined|LaTeX Warning|Missing character" out.txt; tail -3 out.txt
rm -f out.txt Anemometro_v2.aux Anemometro_v2.log Anemometro_v2.out
