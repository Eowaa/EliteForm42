#!/bin/bash
# Kiosk-Panel fuer Home Assistant auf dem Acer (als root ausfuehren: sudo bash kiosk.sh)
# Stand 10.12.2026: cage + Chromium, Benutzer kiosk ohne sudo, Autologin auf tty1.
set -u
pacman -Syu --needed --noconfirm cage chromium noto-fonts zram-generator
printf '[zram0]\nzram-size = ram / 2\n' > /etc/systemd/zram-generator.conf
grep -q 'audit=0' /etc/default/grub || sed -i 's/^GRUB_CMDLINE_LINUX_DEFAULT="/&audit=0 /' /etc/default/grub
grub-mkconfig -o /boot/grub/grub.cfg
id kiosk >/dev/null 2>&1 || useradd -m -s /bin/bash kiosk
echo 'http://192.168.0.139:8123/panel-wand/home' > /etc/kiosk-url
cat > /usr/local/bin/kiosk <<'EOF'
#!/bin/bash
URL=$(cat /etc/kiosk-url)
export LANGUAGE=de LANG=de_DE.UTF-8   # deutsche Oberfläche (Chromium unter Linux liest die Umgebung)
exec cage -s -- chromium --kiosk --lang=de-DE --no-first-run --noerrdialogs --disable-infobars --password-store=basic --ozone-platform=wayland "$URL"
EOF
chmod 755 /usr/local/bin/kiosk
grep -q kiosk /home/kiosk/.bash_profile || echo '[ "$(tty)" = /dev/tty1 ] && exec /usr/local/bin/kiosk' >> /home/kiosk/.bash_profile
mkdir -p /etc/systemd/system/getty@tty1.service.d
cat > /etc/systemd/system/getty@tty1.service.d/autologin.conf <<'EOF'
[Service]
ExecStart=
ExecStart=-/sbin/agetty -o '-p -f -- \\u' --noclear --autologin kiosk %I $TERM
EOF
echo blacklist r8723bs > /etc/modprobe.d/no-wlan.conf   # internes WLAN: Treiber-Oops, wird nicht gebraucht
grep GRUB_CMDLINE_LINUX_DEFAULT /etc/default/grub; echo FERTIG
