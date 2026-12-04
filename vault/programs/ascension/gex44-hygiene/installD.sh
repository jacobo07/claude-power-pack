set -e
B=/root/backups/hygiene-$(date -u +%Y%m%dT%H%M%SZ); mkdir -p $B
[ -e /etc/tmpfiles.d/tmp.conf ] && cp -a /etc/tmpfiles.d/tmp.conf $B/ || echo "no prior /etc/tmpfiles.d/tmp.conf" > $B/README
cat > /etc/tmpfiles.d/tmp.conf <<'EOF'
# GEX44 Owner 2026-12-04 (pane c42b7aea, disk map): age /tmp at 3 days instead of the distro 30d.
# Measured: ~100k leaked test/gate scratch dirs per day (tcm_*, cfm_*, lca-*, orca-prepare-gate-*).
# Revert: rm /etc/tmpfiles.d/tmp.conf (the distro /usr/lib/tmpfiles.d/tmp.conf, 30d, applies again).
D /tmp 1777 root root 3d
x /tmp/cc-daemon-*
x /tmp/tmux-*
x /tmp/ssh-*
x /tmp/systemd-private-*
x /tmp/snap-private-tmp
EOF
cat > /etc/logrotate.d/gex44-local <<'EOF'
# GEX44 Owner 2026-12-04 (pane c42b7aea): these logs had no rotation (mcral daemon.log reached 2.6G in a crash loop).
/var/log/mcral/*.log /var/log/kobii-*.log {
    daily
    maxsize 200M
    rotate 5
    compress
    delaycompress
    missingok
    notifempty
    copytruncate
    su root root
}
EOF
systemd-tmpfiles --cat-config 2>/dev/null | grep -nE "^D /tmp|^x /tmp" | head
logrotate -d /etc/logrotate.d/gex44-local 2>&1 | grep -iE "error|considering log|log needs rotating|does not need" | head -12
echo "installed; backup dir $B"
