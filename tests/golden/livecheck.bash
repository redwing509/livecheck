# stdin: sha \t size \t mtime \t path(relative to /)
m=0;c=0;miss=0;bad=0
while IFS=$'\t' read -r h sz mt p; do
  f="/$p"; [ -f "$f" ] || { miss=$((miss+1)); continue; }
  l=$(sha256sum "$f" | cut -d' ' -f1)
  if [ "$l" = "$h" ]; then m=$((m+1)); elif [ "$(stat -c %Y "$f")" -gt "$mt" ]; then c=$((c+1)); else bad=$((bad+1)); echo "MISMATCH $f"; fi
done
echo "match=$m changed-since-snapshot=$c missing-now=$miss unexplained-mismatch=$bad"
