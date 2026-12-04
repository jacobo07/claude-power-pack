#!/bin/bash
# One-pass read-only disk map (Owner 2026-12-04). Hardlinks counted once. Output /root/diskscan/scan2-<UTC>.txt
O=/root/diskscan/scan2-$(date -u +%m%dT%H%M).txt
NOW=$(date +%s)
{
date -u +%FT%TZ; df -B1G / | tail -1; df -i / | tail -1
timeout 5400 nice -n 15 ionice -c2 -n7 find / -xdev \( -type f -o -type l \) -printf '%k\t%T@\t%n\t%i\t%p\n' 2>/dev/null | awk -F'\t' -v now="$NOW" '
{ kb=$1; if ($3>1) { if (seen[$4]++) next }
  p=$5; n=split(p,a,"/"); tk+=kb; tf++
  k=""; for(i=2;i<=5&&i<n;i++){ k=k"/"a[i]; S[i-1,k]+=kb; C[i-1,k]++ }
  kind="other"
  if (p ~ /\/\.claude\/worktrees\//) kind="worktrees(all)"
  if (p ~ /\/\.git\//) kind=kind"+git"
  else if (p ~ /\/node_modules\//) kind=kind"+node_modules"
  else if (p ~ /\/(\.venv|venv)\//) kind=kind"+venv"
  else if (p ~ /\/__pycache__\//) kind=kind"+pycache"
  else if (p ~ /\/(\.zig-cache|zig-cache|zig-out)\//) kind=kind"+zig"
  else if (p ~ /\/orig\//) kind=kind"+orig"
  else if (p ~ /\/(build|target|dist|out)\//) kind=kind"+build"
  else if (p ~ /^\/tmp\//) kind=kind"+tmp"
  else if (p ~ /\/var\/log\//) kind=kind"+log"
  K[kind]+=kb; KC[kind]++
  d=(now-$2)/86400; b=(d<3)?"a.0-3d":(d<14)?"b.3-14d":(d<30)?"c.14-30d":(d<60)?"d.30-60d":"e.60d+"
  A[b]+=kb; AC[b]++
  if (kb>1048576) big[p]=kb
}
END{
 printf "\nTOTAL %.1fG in %d files (hardlinks once)\n", tk/2^20, tf
 for (lv=1; lv<=4; lv++) {
   printf "\n=== depth %d: top by size (G, files)\n", lv
   cmd="sort -rn | head -" (lv==1?25:(lv==2?40:60))
   for (x in S) { split(x,q,SUBSEP); if (q[1]==lv && S[x]>=1048576) printf "%9.1f %10d %s\n", S[x]/2^20, C[x], q[2] | cmd }
   close(cmd)
 }
 print "\n=== depth 2: top by FILE COUNT"
 cmd="sort -rn | head -25"
 for (x in C) { split(x,q,SUBSEP); if (q[1]==2) printf "%10d %9.1fG %s\n", C[x], S[x]/2^20, q[2] | cmd }
 close(cmd)
 print "\n=== by kind (G, files)"; cmd="sort -rn"
 for (k in K) printf "%9.1f %10d %s\n", K[k]/2^20, KC[k], k | cmd
 close(cmd)
 print "\n=== by age of mtime (G, files)"; cmd="sort -k3"
 for (b in A) printf "%9.1f %10d %s\n", A[b]/2^20, AC[b], b | cmd
 close(cmd)
 print "\n=== files >1G"; cmd="sort -rn | head -50"
 for (p in big) printf "%7.1fG %s\n", big[p]/2^20, p | cmd
 close(cmd)
}'
echo "find_rc=${PIPESTATUS[0]}"
echo; echo "=== docker"; docker system df 2>/dev/null; journalctl --disk-usage 2>/dev/null
echo "DONE $(date -u +%FT%TZ)"
} > "$O" 2>&1
