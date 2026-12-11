#!/bin/bash
# acer.sh – Arch Linux offline vom Live-System auf die interne eMMC kopieren
# Geraet: Acer Aspire Switch 10 (Bay Trail, 32-Bit-UEFI)
# Aufruf im Arch-Live-System:
#   mkdir /v; mount /dev/mapper/VentoyPart /v; bash /v/acer.sh
#
# Hinweis: Das Kopieren des Live-Systems ist laut ArchWiki keine offiziell
# unterstuetzte Installationsart. Dieses Skript entfernt deshalb die
# Live-Sonderkonfiguration. Nach dem ersten Netzzugang: pacman -Syu

set -Eeuo pipefail

ZIEL=/dev/mmcblk1
ESP=${ZIEL}p1
ROOTP=${ZIEL}p2
MIN_BYTES=28000000000   # ca. 28 GB
MAX_BYTES=33000000000   # ca. 33 GB
HOSTNAME_NEU=acer-panel
ADMIN="admin"

SKRIPTDIR=$(cd "$(dirname "$0")" && pwd)
LOG="$SKRIPTDIR/acer-install.log"
if ! touch "$LOG" 2>/dev/null; then LOG=/root/acer-install.log; fi
exec > >(tee -a "$LOG") 2>&1

rot()  { printf '\n\033[1;31m%s\033[0m\n' "$*"; }
gruen(){ printf '\n\033[1;32m%s\033[0m\n' "$*"; }
info() { printf '\n\033[1;33m==> %s\033[0m\n' "$*"; }
GELOESCHT=0
zustand(){ if [ "$GELOESCHT" = 1 ]; then rot "Die eMMC ist bereits geloescht. Nach Neustart kann das Skript erneut laufen.";
           else rot "Es wurde nichts geaendert."; fi; }
stopp(){ rot "ABBRUCH: $*"; zustand; rot "Bitte Foto an Claude schicken. Log: $LOG"; exit 1; }
trap 'rot "FEHLER in Zeile $LINENO (Befehl: $BASH_COMMAND)."; zustand; rot "Bitte Foto an Claude schicken. Log: $LOG"' ERR

echo "==== acer.sh gestartet: $(date) ===="

# --- Deutsche Tastatur fuer diese Sitzung (wichtig fuer Passwoerter) ---------
loadkeys de-latin1 2>/dev/null || true
dmesg -n 1 2>/dev/null || true

# --- 1. Sicherheitspruefungen (aendern nichts) -------------------------------
info "Schritt 1/7: Pruefungen"

[ "$(id -u)" -eq 0 ] || stopp "Muss als root laufen."
[ -d /run/archiso ] || stopp "Kein Arch-Live-System erkannt."
[ -b "$ZIEL" ] || stopp "$ZIEL nicht gefunden."

TYP=$(lsblk -dno TYPE "$ZIEL")
TRAN=$(lsblk -dno TRAN "$ZIEL" | tr -d ' ')
BYTES=$(lsblk -bdno SIZE "$ZIEL")
[ "$TYP" = "disk" ] || stopp "$ZIEL ist keine Festplatte (Typ: $TYP)."
[ "$TRAN" != "usb" ] || stopp "$ZIEL ist ein USB-Geraet – falsches Ziel!"
[ "$BYTES" -ge "$MIN_BYTES" ] && [ "$BYTES" -le "$MAX_BYTES" ] \
  || stopp "$ZIEL hat unerwartete Groesse ($BYTES Bytes), erwartet ca. 29 GB."

DEVNAME=$(basename "$ZIEL")
[ "$(cat "/sys/block/$DEVNAME/device/type" 2>/dev/null)" = "MMC" ] \
  || stopp "$ZIEL ist keine eingebaute eMMC (evtl. SD-Karte) – falsches Ziel!"
[ -b "${ZIEL}boot0" ] || stopp "$ZIEL hat keine eMMC-Bootpartition – falsches Ziel!"
if [ -n "$(lsblk -nro MOUNTPOINTS "$ZIEL" | tr -d '[:space:]')" ]; then
  stopp "Eine Partition auf $ZIEL ist eingehaengt. Erst neu starten."
fi
for m in /run/archiso/bootmnt "$SKRIPTDIR"; do
  src=$(findmnt -no SOURCE --target "$m" 2>/dev/null) || continue
  if lsblk -nso NAME "$src" 2>/dev/null | grep -qx "$DEVNAME"; then
    stopp "$m liegt auf $ZIEL – falsches Ziel!"
  fi
done
if mountpoint -q /mnt; then stopp "/mnt ist bereits belegt. Erst neu starten."; fi

FW=$(cat /sys/firmware/efi/fw_platform_size 2>/dev/null || echo "?")
case "$FW" in
  32) GRUB_TARGET=i386-efi ;;
  64) GRUB_TARGET=x86_64-efi ;;
  *)  stopp "Kein UEFI erkannt (fw_platform_size=$FW)." ;;
esac
[ -d "/usr/lib/grub/$GRUB_TARGET" ] || stopp "GRUB-Dateien fuer $GRUB_TARGET fehlen."

KVER=$(uname -r)
KERNEL_SRC=""
for k in "/usr/lib/modules/$KVER/vmlinuz" "/run/archiso/bootmnt/arch/boot/x86_64/vmlinuz-linux"; do
  if [ -s "$k" ]; then KERNEL_SRC="$k"; break; fi
done
[ -n "$KERNEL_SRC" ] || stopp "Kernel-Datei nicht gefunden."

for cmd in sgdisk mkfs.fat mkfs.ext4 genfstab arch-chroot grub-install mkinitcpio; do
  command -v "$cmd" >/dev/null || stopp "Programm $cmd fehlt."
done

echo "Firmware: ${FW}-Bit-UEFI  -> GRUB-Ziel: $GRUB_TARGET"
echo "Kernel:   $KVER  (Quelle: $KERNEL_SRC)"
echo "Ziel:     $ZIEL  ($((BYTES/1000000000)) GB, Typ $TYP, kein USB)"
gruen "Alle Pruefungen OK."

# --- 2. Bestaetigung ----------------------------------------------------------
info "Schritt 2/7: Bestaetigung"
lsblk -o NAME,SIZE,TYPE,FSTYPE,LABEL "$ZIEL"
rot "ACHTUNG: ALLES auf $ZIEL wird GELOESCHT (Windows, Recovery, alle Dateien)."
rot "Der USB-Stick (sda) wird NICHT angefasst."
printf '\nZum Fortfahren LOESCHEN eintippen (Grossbuchstaben) und Enter: '
read -r ANTWORT
[ "$ANTWORT" = "LOESCHEN" ] || stopp "Nicht bestaetigt – nichts geloescht."

# --- 3. Partitionieren und formatieren ---------------------------------------
info "Schritt 3/7: Partitionieren (ESP 512 MB + Rest Linux)"
GELOESCHT=1
wipefs -af "$ZIEL"
sgdisk --zap-all "$ZIEL"
sgdisk -n1:0:+512M -t1:ef00 -c1:ESP "$ZIEL"
sgdisk -n2:0:0     -t2:8300 -c2:root "$ZIEL"
partprobe "$ZIEL" 2>/dev/null || true
udevadm settle
for _ in $(seq 1 20); do [ -b "$ROOTP" ] && break; sleep 1; done
[ -b "$ESP" ] && [ -b "$ROOTP" ] || stopp "Neue Partitionen nicht gefunden."

mkfs.fat -F 32 -n ESP "$ESP"
mkfs.ext4 -F -L acer-root "$ROOTP"
mount "$ROOTP" /mnt

# --- 4. Live-System kopieren ---------------------------------------------------
info "Schritt 4/7: Kopiere System auf die eMMC – dauert 10-30 Minuten. NICHT ausschalten!"
if command -v rsync >/dev/null; then
  rsync -aHAXx --info=progress2 / /mnt/ || [ $? -eq 24 ]   # 24 = Dateien waehrend Kopie verschwunden (harmlos)
else
  echo "(keine Fortschrittsanzeige – bitte geduldig warten)"
  cp -ax / /mnt
fi
mkdir -p /mnt/boot
mount "$ESP" /mnt/boot
install -Dm644 "$KERNEL_SRC" /mnt/boot/vmlinuz-linux
genfstab -U /mnt > /mnt/etc/fstab
echo "--- fstab ---"; cat /mnt/etc/fstab
rmdir /mnt/v 2>/dev/null || true

# Spiegelserver fuer spaeter (Live-System hat oft keine gueltige mirrorlist)
cat > /mnt/etc/pacman.d/mirrorlist <<'EOF'
Server = https://geo.mirror.pkgbuild.com/$repo/os/$arch
Server = https://ftp.fau.de/archlinux/$repo/os/$arch
Server = https://mirror.netcologne.de/archlinux/$repo/os/$arch
EOF

# --- 5. Einrichtung im neuen System (chroot) ---------------------------------
info "Schritt 5/7: Live-Sonderkonfiguration entfernen und System einrichten"
cat > /mnt/root/acer-chroot.sh <<'CHROOT'
#!/bin/bash
set -Eeuo pipefail
trap 'printf "\n\033[1;31mFEHLER im chroot, Zeile %s: %s\033[0m\n" "$LINENO" "$BASH_COMMAND"' ERR
GRUB_TARGET="$1"; HOSTNAME_NEU="$2"; ADMIN="$3"

# Live-spezifische Dateien (archiso releng-Profil)
rm -f /etc/systemd/journald.conf.d/volatile-storage.conf
rm -f /etc/systemd/logind.conf.d/do-not-suspend.conf
rm -f /etc/ssh/sshd_config.d/10-archiso.conf
rm -f /etc/systemd/system-generators/systemd-gpt-auto-generator
rm -rf /etc/systemd/system/getty@tty1.service.d
rm -f /etc/motd /root/.automated_script.sh /root/.zlogin
rm -rf /root/.gnupg
rm -f /usr/local/bin/choose-mirror /usr/local/bin/Installation_guide /usr/local/bin/livecd-sound
rm -rf /usr/local/share/livecd-sound
rm -f /etc/udev/rules.d/81-dhcpcd.rules
rm -f /etc/ssh/ssh_host_*            # werden beim ersten Start neu erzeugt

cd /etc/systemd/system
rm -f pacman-init.service etc-pacman.d-gnupg.mount choose-mirror.service \
      livecd-talk.service livecd-alsa-unmuter.service
rm -f multi-user.target.wants/{pacman-init,choose-mirror,livecd-talk,reflector,ModemManager,hv_fcopy_daemon,hv_kvp_daemon,hv_vss_daemon,vboxservice,vmtoolsd,vmware-vmblock-fuse}.service
rm -f sound.target.wants/livecd-alsa-unmuter.service
rm -rf cloud-init.target.wants dbus-org.freedesktop.ModemManager1.service
rm -f sockets.target.wants/pcscd.socket
cd /

if [ -d /etc/pacman.d/hooks ]; then
  { grep -Frl 'remove from airootfs' /etc/pacman.d/hooks/ || true; } | xargs -r rm -f --
fi

# Maschinen-ID neu
rm -f /etc/machine-id
systemd-machine-id-setup >/dev/null

# mkinitcpio: archiso-Einstellungen weg, Standard-Hooks, eigenes Preset
mkdir -p /etc/mkinitcpio.conf.d
rm -f /etc/mkinitcpio.conf.d/*.conf
cat > /etc/mkinitcpio.conf.d/99-acer.conf <<'EOF'
HOOKS=(base systemd autodetect microcode modconf kms keyboard sd-vconsole block filesystems fsck)
COMPRESSION="zstd"
EOF
cat > /etc/mkinitcpio.d/linux.preset <<'EOF'
ALL_kver="/boot/vmlinuz-linux"
PRESETS=('default' 'fallback')
default_image="/boot/initramfs-linux.img"
fallback_image="/boot/initramfs-linux-fallback.img"
fallback_options="-S autodetect"
EOF

# Sprache, Tastatur, Zeit, Name
echo "$HOSTNAME_NEU" > /etc/hostname
printf '127.0.0.1 localhost\n::1 localhost\n127.0.1.1 %s\n' "$HOSTNAME_NEU" > /etc/hosts
ln -sf /usr/share/zoneinfo/Europe/Berlin /etc/localtime
printf 'KEYMAP=de-latin1\n' > /etc/vconsole.conf
sed -i 's/^#\(de_DE.UTF-8 UTF-8\)/\1/; s/^#\(en_US.UTF-8 UTF-8\)/\1/' /etc/locale.gen
if locale-gen; then
  echo "LANG=de_DE.UTF-8" > /etc/locale.conf
else
  echo "LANG=C.UTF-8" > /etc/locale.conf
fi
systemctl enable systemd-timesyncd.service >/dev/null 2>&1 || true

if grep -q archiso /etc/mkinitcpio.conf; then echo "WARNUNG: archiso in mkinitcpio.conf (wird durch 99-acer.conf ueberschrieben)"; fi
mkinitcpio -P

# Pacman-Schluesselbund
pacman-key --init
pacman-key --populate

# Passwoerter
printf '\n\033[1;33m==> Passwort fuer root festlegen (wird beim Tippen nicht angezeigt):\033[0m\n'
until passwd root; do echo "Nicht gleich – bitte nochmal."; done

if ! id "$ADMIN" >/dev/null 2>&1; then
  useradd -m -G wheel -s /bin/bash "$ADMIN"
fi
printf '\n\033[1;33m==> Passwort fuer Benutzer %s festlegen:\033[0m\n' "$ADMIN"
until passwd "$ADMIN"; do echo "Nicht gleich – bitte nochmal."; done
if [ -x /usr/bin/sudo ]; then
  echo '%wheel ALL=(ALL:ALL) ALL' > /etc/sudoers.d/10-wheel
  chmod 440 /etc/sudoers.d/10-wheel
  visudo -cf /etc/sudoers.d/10-wheel
fi

# Bootloader: 32-Bit-UEFI -> BOOTIA32.EFI
if ! grub-install --target="$GRUB_TARGET" --efi-directory=/boot --boot-directory=/boot --bootloader-id=GRUB; then
  echo "Hinweis: NVRAM-Eintrag fehlgeschlagen – Fallback-Pfad folgt."
fi
grub-install --target="$GRUB_TARGET" --efi-directory=/boot --boot-directory=/boot --removable
sed -i 's/^GRUB_TIMEOUT=.*/GRUB_TIMEOUT=2/' /etc/default/grub
grub-mkconfig -o /boot/grub/grub.cfg
echo "CHROOT-OK"
CHROOT

arch-chroot /mnt /bin/bash /root/acer-chroot.sh "$GRUB_TARGET" "$HOSTNAME_NEU" "$ADMIN"
rm -f /mnt/root/acer-chroot.sh

# --- 6. Kontrolle --------------------------------------------------------------
info "Schritt 6/7: Kontrolle"
ls -la /mnt/boot /mnt/boot/EFI/BOOT || true
[ -f /mnt/boot/EFI/BOOT/BOOTIA32.EFI ] || [ -f /mnt/boot/EFI/BOOT/BOOTX64.EFI ] \
  || stopp "Kein Bootloader auf der ESP gefunden."
[ -f /mnt/boot/vmlinuz-linux ] && [ -f /mnt/boot/initramfs-linux.img ] \
  || stopp "Kernel oder initramfs fehlt in /boot."
grep -q vmlinuz-linux /mnt/boot/grub/grub.cfg || stopp "grub.cfg enthaelt keinen Kernel-Eintrag."
efibootmgr 2>/dev/null || true
lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINTS "$ZIEL"
df -h /mnt /mnt/boot
cp "$LOG" /mnt/root/ 2>/dev/null || true

# --- 7. Abschluss --------------------------------------------------------------
info "Schritt 7/7: Aushaengen"
sync
umount -R /mnt
gruen "FERTIG. Arch ist auf der eMMC installiert."
echo "Jetzt:  poweroff  eintippen, USB-Stick abziehen, Acer einschalten."
echo "Anmelden als: $ADMIN (oder root) mit dem eben gesetzten Passwort."
echo "Log: $LOG (Kopie auch im neuen System unter /root/)"
