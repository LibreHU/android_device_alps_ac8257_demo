#!/system/bin/sh
#
# Copyright (C) 2026 LibreHU
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# LibreHU : calibration d'usine de la dalle tactile Goodix des autoradios Jancar (UJC201 / AC8257, JCAC10003 /
# AC8227L), comme ivi-services sous le stock. Le pilote GT9xx Jancar applique la matrice "A B C D E F Div" de
# gt9xx_props ; elle vient de /jancar/config, noeud de l'identifiant de la dalle (19 premiers caracteres de
# /proc/gt9xx_config). Sans elle (identite), le tactile tombe hors de l'ecran ou est inverse.
# Fichiers dans l'ordre d'ivi-services (TouchEventUtil.<init> / initTouchParameter, meme code sur AC8257 et AC8227L) :
# pointercal-<grand>x<petit>.xml si l'ecran n'est pas 1024x600, puis pointercal.xml ; le premier qui a la dalle gagne.
# Taille de l'ecran : fb0/modes (« U:720x1280p-0 »), sinon librehu_rotation (FBIOGET_VSCREENINFO), sinon
# TOUCHCAL_SCREEN (setenv du service ; AC8227L : 1024x600), sinon 720x1280 (UJC201).
# ROM : lance en root au demarrage, apres le montage de /jancar ; une calibration faite dans LibreHU-service la
# remplace ensuite. TWRP : /jancar n'est pas monte, la partition est montee en lecture seule dans /tmp le temps de lire.
for P in "$TOUCHCAL_PROPS" /sys/devices/platform/touch/gt9xx_props /sys/devices/soc/soc:touch@/gt9xx_props; do
    [ -n "$P" ] && [ -e "$P" ] && { PROPS=$P; break; }
done
CFG=${TOUCHCAL_CFG:-/proc/gt9xx_config}
DIR=${TOUCHCAL_DIR:-/jancar/config}
[ -n "$PROPS" ] && [ -w "$PROPS" ] || { echo "touchcal: gt9xx_props absent ou non inscriptible (lancer en root)"; exit 1; }
MNT=""
if [ ! -d "$DIR" ]; then
    MNT=/tmp/touchcal_jancar
    mkdir -p "$MNT"
    for B in /dev/block/platform/bootdevice/by-name/jancar /dev/block/by-name/jancar \
             /dev/block/platform/soc/11230000.mmc/by-name/jancar; do
        [ -e "$B" ] && mount -t ext4 -o ro "$B" "$MNT" 2>/dev/null && { DIR=$MNT/config; break; }
    done
    [ "$DIR" = "$MNT/config" ] || { echo "touchcal: jancar non montable"; exit 1; }
fi
done_cal() { [ -n "$MNT" ] && umount "$MNT" 2>/dev/null; exit "$1"; }
ID=$(head -c 19 "$CFG" 2>/dev/null)
[ -n "$ID" ] || { echo "touchcal: identifiant de dalle illisible ($CFG)"; done_cal 1; }
MODE=$(head -n 1 "${TOUCHCAL_MODES:-/sys/class/graphics/fb0/modes}" 2>/dev/null)
WH=${MODE#*:}
WH=${WH%%p*}
case "$WH" in [1-9]*x[1-9]*) ;; *) WH=$(librehu_rotation 2>/dev/null); WH=${WH##* } ;; esac
case "$WH" in [1-9]*x[1-9]*) ;; *) WH=${TOUCHCAL_SCREEN:-720x1280} ;; esac
SW=${WH%%x*}
SH=${WH#*x}
case "$SW:$SH" in *[!0-9:]*|:*|*:) SW=720; SH=1280 ;; esac
[ "$SW" -lt "$SH" ] && { T=$SW; SW=$SH; SH=$T; }
if [ "$SW" = 1024 ] && [ "$SH" = 600 ]; then
    FILES="$DIR/pointercal.xml"
else
    FILES="$DIR/pointercal-${SW}x$SH.xml $DIR/pointercal.xml"
fi
for F in $FILES; do
    [ -r "$F" ] || continue
    NODE=$(sed -n "/<node touch=\"$ID\">/,/<\/node>/p" "$F")
    [ -n "$NODE" ] || continue
    M=""
    for K in A B C D E F Div; do
        V=$(echo "$NODE" | sed -n "s/.*<item id=\"$K\">\(-\{0,1\}[0-9]\{1,\}\)<\/item>.*/\1/p" | head -n 1)
        [ -n "$V" ] || { M=""; break; }
        M="$M$V "
    done
    case "$M" in ""|*" 0 ") continue;; esac
    echo "$M" > "$PROPS" || { echo "touchcal: ecriture de $PROPS impossible"; done_cal 1; }
    echo "touchcal: $ID -> $M($F)"
    log -p i -t LibreHU-Touch "calibration $ID -> $M($F)" 2>/dev/null
    done_cal 0
done
echo "touchcal: aucune calibration pour la dalle $ID dans $DIR"
log -p w -t LibreHU-Touch "no calibration for panel $ID in $DIR" 2>/dev/null
done_cal 1
