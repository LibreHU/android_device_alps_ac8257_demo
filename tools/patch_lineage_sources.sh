#!/bin/bash
#
# Branche crdroid-9.0 (crDroid 5 (Android 9)) : sources crDroid (fork de LineageOS), memes correctifs que lineage-16.0.
#
# Copyright (C) 2026 LibreHU
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# Corrige les sources LineageOS 16.0 la ou elles empechent de demarrer sur le vendor stock de l'UJC201. A lancer depuis
# la racine des sources (~/android/lineage), apres chaque repo sync : repo sync remet les fichiers d'origine.
# Sans argument : corrige ; --check : dit seulement s'il reste quelque chose a corriger (code 1 si oui).
# Codes : 0 = sources corrigees, 1 = reste a corriger (--check), 2 = fichier introuvable, 3 = sources inattendues.
#
# 1. system/core/fs_mgr/fs_mgr.cpp, fs_mgr_is_device_unlocked() : fs_mgr ne croit l'unite deverrouillee que si
#    androidboot.verifiedbootstate vaut "orange". Le LK de Jancar annonce "green" meme deverrouille (getprop de l'unite
#    sous le stock : ro.boot.verifiedbootstate=green, ro.boot.vbmeta.device_state=unlocked, rapports LibreHU Helper du
#    04/11 et du 10/11/2026) ; avec le drapeau VERIFICATION_DISABLED de vbmeta, il ne passe meme aucun
#    androidboot.vbmeta.* : libavb saute alors avb_append_options (avb_slot_verify.c) ; ligne de commande du noyau de
#    l'essai du 12/11 : verifiedbootstate=green, root=PARTUUID=... de libavb, rien d'autre. Or fastboot
#    --disable-verity / --disable-verification modifie les drapeaux de l'en-tete de vbmeta, que couvre son empreinte
#    (external/avb/libavb/avb_vbmeta_image.c) : libavb rend ERROR_VERIFICATION, que fs_mgr refuse sur une unite qu'il
#    croit verrouillee. Console de l'essai du 12/11 (console-ramoops) :
#      init: [libfs_mgr]ERROR_VERIFICATION isn't allowed when the device is LOCKED
#      init: Failed to setup verity for '/vendor'
#      init: Failed to mount required partitions early ...
#      init: Reboot start, reason: reboot, rebootTarget: bootloader
#    La fonction considere desormais l'unite deverrouillee si vbmeta.device_state vaut "unlocked" ou est absent ; seul
#    un "locked" explicite du LK garde fs_mgr strict. Un vbmeta qui ne se verifie pas n'arrive jusqu'a l'init que si
#    le LK l'a accepte : le refuser n'apporte rien. Le system stock de Jancar demarre avec ce meme vbmeta modifie.
#
# 2. device/lineage/sepolicy/common/private/genfs_contexts : "genfscon fuseblk / u:object_r:vfat:s0".
#    La politique vendor stock de Jancar (vendor_sepolicy.cil, ligne 1) etiquette deja fuseblk en sdcardfs. Au
#    demarrage, l'init d'Android 9 compile la politique system + vendor avec secilc, qui refuse deux genfscon
#    differents pour le meme systeme de fichiers et le meme chemin ("Found conflicting genfscon rules",
#    libsepol/cil/src/cil_post.c, __cil_post_process_context_rules) ; l'init ne charge alors aucune politique
#    ("Unable to load SELinux policy", system/core/init/selinux.cpp) et son LOG(FATAL) redemarre en bootloader
#    (system/core/init/log.cpp, InitAborter). La ligne LineageOS est retiree : fuseblk garde l'etiquette du vendor,
#    comme sous le stock. Verifie hors de l'unite : secilc sur le plat_sepolicy.cil du build + mapping 28.0 +
#    plat_pub_versioned.cil et vendor_sepolicy.cil du vendor stock : echec avec la ligne, compile sans.
#
# 3. frameworks/native (lineage-patches/frameworks_native) : la dalle est en portrait (720 x 1280, fb0 « U:720x1280p »)
#    et montee en paysage ; le stock la tourne avec persist.sf.hwrotation=90, propriete du SurfaceFlinger de MediaTek
#    que celui d'AOSP ignore (il ne lit que primaryDisplayOrientation du configstore, a 0 dans le vendor stock).
#    SurfaceFlinger prend persist.librehu.display_rotation (sinon ro.librehu.display_rotation, pose au demarrage par librehu_rotation) ;
#    l'InputReader tourne le tactile interne d'autant (premier demarrage du 12/11 : image et tactile en portrait).
#
# 4. frameworks/base (lineage-patches/frameworks_base) : retroeclairage Jancar inverse (lcd-backlight 0 = maximum,
#    179 = minimum ; le system stock compense, TWRP aussi dans touchfix) : LightsService convertit la luminosite
#    d'Android quand ro.librehu.backlight_inverted vaut true (device.mk).
#
# 5. packages/apps/Bluetooth (lineage-patches/packages_apps_Bluetooth) : en A2DP sink, Android 9 ne prend le focus audio
#    que sur une lecture locale (appli multimedia d'Android Automotive) ou sur une TV / un objet connecte ; sinon il
#    jette le son du telephone et le met en pause (A2dpSinkStreamHandler, SRC_STR_START / SRC_PLAY). Comme
#    a2dp_sink_automatically_request_audio_focus d'Android 10, le focus est pris quand le telephone lance la lecture,
#    si ro.librehu.a2dp_sink_auto_focus vaut true (device.mk). Logcat du 14/11/2026 : musique Bluetooth muette.
#
# 6. system/vold (lineage-patches/system_vold) : cles USB d'un Mac. vold ne fait un volume public que des partitions
#    FAT / NTFS / exFAT / Linux, et le blkid d'e2fsprogs ne connait pas APFS. Partitions MBR 0xaf et GPT Apple HFS+ /
#    APFS acceptees, APFS reconnu a sa signature « NXSB », hfs / hfsplus montes au nom de media_rw (comme vfat),
#    apfs en lecture seule. Monte seulement si le noyau connait le systeme de fichiers (/proc/filesystems).
#    NTFS (ntfs-3g, FUSE) et exFAT (noyau + mkfs/fsck.exfat) : deja dans le vold de LineageOS 16.
#
# 7. frameworks/av (lineage-patches/frameworks_av) : cameras masquees et orientation forcee, comme la 17.1 (son
#    correctif n° 11). Le HAL camera Jancar declare des identifiants sans camera derriere (2, 10, 11, 12 sur l'unite
#    du 21/11 : ouverture en -38) et dit « arriere » de toutes sauf une : l'appli Camera (premiere arriere, premiere
#    avant) ouvrait la 2, morte. CameraProviderManager lit persist.librehu.camera.hidden (« 2,10,11,12 ») et
#    persist.librehu.camera.facing (« 3:back,0:front,8:external ») ; LibreHU-service les pose et redemarre
#    cameraserver. Sans ces proprietes, rien ne change.
#
# 8. frameworks/opt/net/wifi (lineage-patches/frameworks_opt_net_wifi) : pas de scan Wi-Fi interne d'Android tant
#    qu'un groupe Wi-Fi Direct est monte (Android Auto / CarPlay sans fil), comme AOSP le fait deja pour Miracast.
#    La puce MediaTek n'a qu'une radio : chaque scan la sort du canal du groupe ; Wi-Fi de l'autoradio non connecte,
#    le scan periodique toutes les 160 s coupait Android Auto sans fil a chaque fois (journaux du 24/11/2026 : lien
#    perdu 15 s apres chaque scan). Les scans demandes par les applis passent toujours.
#
# 9. packages/apps/Bluetooth (lineage-patches/packages_apps_Bluetooth) : appels Bluetooth sans son (kit mains libres,
#    cote voiture). Telecom d'AOSP met un appel HFP en MODE_IN_CALL : le HAL audio Autochips ouvre alors la voix d'un
#    modem que l'unite n'a pas (AudioALSASpeechPhoneCallController, SpeechDriverDummy « modem not ready », plus de 1000
#    fois pendant un appel des journaux du 25/11/2026), et rien ne passe. Le stock garde un appel Bluetooth en
#    MODE_IN_COMMUNICATION (son Telecom : CallAudioModeStateMachine, « [hj_bt]BT call in MODE_IN_COMMUNICATION ») et son
#    appli Bluetooth envoie au HAL les cles Autochips atc_hfp_set_sampling_rate, atc_hfp_enable et atc_hfp_volume au
#    lieu des hfp_* d'AOSP (HeadsetClientStateMachine, AtcUtils.isAtcAOSPSupport). Le correctif fait de meme dans
#    l'appli Bluetooth : la connexion HFP est declaree VoIP (Telecom choisit alors MODE_IN_COMMUNICATION) et les cles
#    deviennent atc_hfp_*, si ro.librehu.hfp_atc_keys vaut bluetooth (device.mk). Limite connue : un appel en conference
#    (deux appels fusionnes) n'a pas de mode VoIP dans l'API de Telecom (android.telecom.Conference).

# 10. frameworks/av (lineage-patches/frameworks_av, 0002) : son des appels Bluetooth presque muet. Le HAL audio
#    Autochips joue le son d'appel (HFP, voie interne AUX_LINE) au volume Set_BT_Phone_Volume (0..10000, 80 tant que
#    personne ne l'a regle). L'AudioFlinger MediaTek du stock (libaudioflinger.so V1.151R6, setStreamVolume) l'envoie
#    a chaque volume du flux appel : volume x 10000. Le correctif fait de meme (marqueur librehuBtPhoneVolume).
# 11. frameworks/av (lineage-patches/frameworks_av, 0003) : radio FM muette en mode direct (patch audio FM tuner ->
#    haut-parleurs, sans piste AudioFlinger). Le HAL met ce volume a 0 a la creation du patch et attend la gestion
#    audio ; celle du stock (libaudiopolicycustomextensions.so, fm_applyGainFromCheckAndSetVolume) envoie le volume
#    media en dB a chaque changement. Le correctif envoie ce gain par setAudioPortConfig (port haut-parleur du patch
#    FM, gain en dB, comme le stock ; lu dans le HAL : la cle SetFmVolume y est ignoree tant que
#    persist.vendor.audiohal.audio_patch_fm vaut 1) au changement du volume media de la sortie principale et a la
#    creation du patch (marqueur librehuFmDirectVolume).
# 12. frameworks/native (lineage-patches/frameworks_native, 0002) : informations d'images pour le pilote GPU GED de
#    MediaTek (GED KPI : frequence du GPU et relance du CPU calees sur les images ; noyaux 4.9 et 4.19 compiles avec
#    MTK_GED_KPI). La libgui MediaTek du stock (classe GedKpiDebug) les donne a chaque dequeue / queue / acquire par
#    /system/lib*/libged_kpi.so (depot vendor) ; la libgui d'AOSP non. Le correctif fait de meme, charge a la demande
#    (sans la bibliotheque : sans effet), poignees hors de BufferQueueCore (ABI inchangee) ; marqueur librehuGedKpi.
# 13. frameworks/av (lineage-patches/frameworks_av, 0004) : clock_nanosleep autorise dans le filtre seccomp des codecs
#    (mediacodec-arm.policy). nanosleep y est deja ; un codec 32 bits du vendor qui attend par clock_nanosleep etait
#    tue par le noyau (SIGSYS). Seul cet appel change ; trouve par ItzHoffe sur sa ROM pour AC8257.
# 14. frameworks/av (lineage-patches/frameworks_av, 0005) : le HAL audio du vendor (vendor.audio-hal-4-0) redemarre avec
#    audioserver, comme dans l'audioserver.rc du stock. AOSP ne connait pas ce nom, et le .rc du HAL (oneshot) compte
#    sur cette regle (marqueur librehuAudioHal40).
# 15. packages/apps/Bluetooth (lineage-patches/packages_apps_Bluetooth, 0003) : l'appli Bluetooth relancee apres un plantage
#    replantait en boucle. MapClientService (messages du telephone) y est arrete sans avoir demarre, et retirait alors
#    une ecoute jamais posee (IllegalArgumentException, Receiver not registered). Comme dans Android 11, l'ecoute est
#    creee au demarrage et retiree seulement si elle existe (marqueur librehuMapStop).
# 16. system/core (lineage-patches/system_core, 0001) : le vendor d'un autre autoradio peut monter une partition sur un dossier
#    absent de ce systeme (racine en lecture seule : il ne peut pas etre cree au demarrage). fs_mgr comptait une erreur, et init
#    ne lancait aucun service principal (animation de demarrage sans fin). La partition est maintenant sautee et dite dans le
#    journal (« No folder ... in this system »), comme une partition « nofail » d'Android. Une partition dont le dossier existe
#    (/data, /cache) arrete le demarrage comme avant (marqueur librehuNoMountPoint).

set -e
TOP=${ANDROID_BUILD_TOP:-$PWD}
PATCHES=$(cd "$(dirname "$0")" && pwd)/lineage-patches
FSMGR=$TOP/system/core/fs_mgr/fs_mgr.cpp
GENFS=$TOP/device/lineage/sepolicy/common/private/genfs_contexts
CHECK=0
SOFT=${LIBREHU_PATCH_SOFT:-0}
# fail <code> <message> : arret (code), ou avertissement en mode souple (LIBREHU_PATCH_SOFT=1, branches crDroid)
fail() {
    echo "patch_lineage_sources: $2" >&2
    if [ "$SOFT" = 1 ]; then echo "::warning::patch_lineage_sources: $2"; TODO=1; return 0; fi
    exit "$1"
}
# mode souple : une commande qui echoue (fichier deplace dans ces sources) n'arrete pas le script
[ "$SOFT" = 1 ] && set +e
[ "$1" = "--check" ] && CHECK=1
TODO=0

for f in "$FSMGR" "$GENFS"; do
    [ -f "$f" ] || { fail 2 "$f introuvable (lancer depuis la racine des sources)"; return 0 2>/dev/null || true; }
done

# 1. fs_mgr : vbmeta.device_state (librehu_device_state = premiere version du 12/11, insuffisante : retiree)
if grep -q 'librehu_vbmeta_state' "$FSMGR"; then
    echo "patch_lineage_sources: system/core/fs_mgr deja corrige"
elif [ $CHECK = 1 ]; then
    echo "patch_lineage_sources: $FSMGR croit l'unite verrouillee (LK Jancar : verifiedbootstate=green)"
    TODO=1
else
    if grep -q 'librehu_device_state' "$FSMGR"; then
        sed -i '/^    \/\/ LibreHU (UJC201) : le LK de Jancar annonce androidboot.verifiedbootstate=green meme deverrouille, avec$/,/^    }$/d' "$FSMGR"
        grep -q 'librehu_device_state' "$FSMGR" && { fail 3 "ancienne correction de $FSMGR non retiree"; return 0 2>/dev/null || true; }
    fi
    if [ "$(grep -c '^bool fs_mgr_is_device_unlocked() {$' "$FSMGR")" != 1 ]; then
        fail 3 "fs_mgr_is_device_unlocked() introuvable dans $FSMGR (sources changees ?)"
        return 0 2>/dev/null || true
    fi
    sed -i '/^bool fs_mgr_is_device_unlocked() {$/r /dev/stdin' "$FSMGR" <<'EOF'
    // LibreHU (UJC201) : le LK de Jancar annonce androidboot.verifiedbootstate=green meme deverrouille et, avec le
    // drapeau VERIFICATION_DISABLED de vbmeta, ne passe aucun androidboot.vbmeta.*. Seul un vbmeta.device_state=locked
    // explicite garde fs_mgr strict : un vbmeta qui ne se verifie pas n'arrive ici que si le LK l'a accepte, et le
    // refuser empeche vendor de se monter (l'init redemarre alors en bootloader).
    std::string librehu_vbmeta_state;
    if (!fs_mgr_get_boot_config("vbmeta.device_state", &librehu_vbmeta_state) ||
        librehu_vbmeta_state == "unlocked") {
        return true;
    }
EOF
    grep -q 'librehu_vbmeta_state' "$FSMGR" || { fail 3 "correction de $FSMGR impossible"; return 0 2>/dev/null || true; }
    echo "patch_lineage_sources: system/core/fs_mgr/fs_mgr.cpp : unite deverrouillee sauf vbmeta.device_state=locked"
fi

# 2. sepolicy : genfscon fuseblk
if ! grep -q '^genfscon fuseblk ' "$GENFS"; then
    echo "patch_lineage_sources: device/lineage/sepolicy deja corrige"
elif [ $CHECK = 1 ]; then
    echo "patch_lineage_sources: $GENFS etiquette encore fuseblk (conflit avec le vendor Jancar)"
    TODO=1
else
    sed -i '/^genfscon fuseblk /d' "$GENFS"
    echo "patch_lineage_sources: genfscon fuseblk retire de device/lineage/sepolicy/common/private/genfs_contexts"
fi

# 3, 4, 5, 6. frameworks, Bluetooth, vold : fichiers de lineage-patches/ (projet, fichier temoin, marqueur, patch, objet)
apply_patch() {
    local proj=$1 witness=$2 mark=$3 p=$4 what=$5
    [ -f "$TOP/$proj/$witness" ] || { fail 2 "$TOP/$proj/$witness introuvable"; return 0 2>/dev/null || true; }
    if grep -q "$mark" "$TOP/$proj/$witness"; then
        echo "patch_lineage_sources: $proj deja corrige ($what)"
    elif [ $CHECK = 1 ]; then
        echo "patch_lineage_sources: $proj sans correctif ($what)"
        TODO=1
    else
        patch -p1 -N -s --dry-run -d "$TOP/$proj" < "$p" >/dev/null \
            || { fail 3 "$p ne s'applique pas sur $proj (sources changees ?)"; return 0 2>/dev/null || true; }
        patch -p1 -N -s -d "$TOP/$proj" < "$p"
        echo "patch_lineage_sources: $proj corrige ($what)"
    fi
}
apply_patch frameworks/native services/surfaceflinger/SurfaceFlinger.cpp librehuRotation \
    "$PATCHES/frameworks_native/0001-librehu-display-rotation.patch" "rotation de la dalle et du tactile"
apply_patch frameworks/base services/core/java/com/android/server/lights/LightsService.java librehu.backlight_inverted \
    "$PATCHES/frameworks_base/0001-librehu-backlight-inverted.patch" "retroeclairage inverse"
apply_patch packages/apps/Bluetooth src/com/android/bluetooth/a2dpsink/A2dpSinkStreamHandler.java librehu.a2dp_sink_auto_focus \
    "$PATCHES/packages_apps_Bluetooth/0001-librehu-a2dp-sink-auto-focus.patch" "focus audio de la musique Bluetooth"
apply_patch system/vold model/PublicVolume.cpp librehu.mac_volumes \
    "$PATCHES/system_vold/0001-librehu-mac-volumes.patch" "cles USB d'un Mac (HFS, HFS+, APFS)"
apply_patch frameworks/av services/camera/libcameraservice/common/CameraProviderManager.cpp librehuCameraHiddenFacing \
    "$PATCHES/frameworks_av/0001-librehu-camera-hidden-facing.patch" "cameras masquees et orientation forcee"
# 8.
apply_patch frameworks/opt/net/wifi service/java/com/android/server/wifi/WifiConnectivityManager.java \
    librehuP2pGroupScanHold \
    "$PATCHES/frameworks_opt_net_wifi/0001-librehu-p2p-group-scan-hold.patch" "pas de scan Wi-Fi pendant un groupe Wi-Fi Direct"
# 9.
apply_patch packages/apps/Bluetooth src/com/android/bluetooth/hfpclient/connserv/HfpClientConnection.java librehuHfpVoipAudioMode \
    "$PATCHES/packages_apps_Bluetooth/0002-librehu-hfp-call-audio-autochips.patch" "audio des appels Bluetooth (voie Autochips)"
# 10.
apply_patch frameworks/av services/audioflinger/AudioFlinger.cpp librehuBtPhoneVolume \
    "$PATCHES/frameworks_av/0002-librehu-bt-phone-volume.patch" "volume du son des appels Bluetooth (Set_BT_Phone_Volume)"
# 11.
apply_patch frameworks/av services/audiopolicy/managerdefault/AudioPolicyManager.cpp librehuFmDirectVolume \
    "$PATCHES/frameworks_av/0003-librehu-fm-direct-volume.patch" "volume de la radio FM en mode direct (setAudioPortConfig)"
# 12.
apply_patch frameworks/native libs/gui/BufferQueueProducer.cpp librehuGedKpi \
    "$PATCHES/frameworks_native/0002-librehu-ged-kpi.patch" "informations d'images pour le GPU MediaTek (GED KPI)"
# 13.
apply_patch frameworks/av services/mediacodec/seccomp_policy/mediacodec-arm.policy \
    '^clock_nanosleep: 1$' \
    "$PATCHES/frameworks_av/0004-librehu-codec-clock-nanosleep.patch" "clock_nanosleep permis aux codecs (seccomp)"
# 14.
apply_patch frameworks/av media/audioserver/audioserver.rc librehuAudioHal40 \
    "$PATCHES/frameworks_av/0005-librehu-audio-hal-restart.patch" "HAL audio du vendor relance avec audioserver"
# 15.
apply_patch packages/apps/Bluetooth src/com/android/bluetooth/mapclient/MapClientService.java librehuMapStop \
    "$PATCHES/packages_apps_Bluetooth/0003-librehu-map-client-stop.patch" "appli Bluetooth relancee apres un plantage"
# 16. (apres 1 : meme fichier)
apply_patch system/core fs_mgr/fs_mgr.cpp librehuNoMountPoint \
    "$PATCHES/system_core/0001-librehu-no-mount-point.patch" "partition d'un autre autoradio sans dossier dans ce systeme"

# mode souple sans --check : le build continue meme s'il manque un correctif (deja signale)
[ "$SOFT" = 1 ] && [ $CHECK = 0 ] && exit 0
exit $TODO
