# LineageOS 17.1 pour l'UJC201 (Jancar, Autochips AC8257) — branche experimentale

> **Branche `crdroid-14.0` : portage crDroid 10 (Android 14), cree le 19/11/2026 depuis `lineage-21.0`.** Sources crDroid
> (`crdroidandroid/android`, branche `14.0`), CI `.github/workflows/crdroid-14.0-build.yml` : correctifs LibreHU en
> avertissements tant qu'ils ne s'appliquent pas, rien de publie avant. L'appli Updater de crDroid lit un autre
> format JSON que celle de LineageOS : flux a refaire avant la premiere publication. Jamais essaye sur l'unite.
> Android 14 : le vendor stock Android 9 (FCM 3, sepolicy 28.0, VNDK 28) n'est plus pris en charge par AOSP 14.

> **Branche `lineage-21.0` : portage LineageOS 21.0 (Android 14), cree le 19/11/2026 depuis `lineage-17.1`.**
> Premiere CI (`.github/workflows/lineage-21.0-build.yml`) : correctifs LibreHU d'Android 10 en avertissements
> tant qu'ils ne sont pas portes, noyau 4.19 `a11-lto32`, flux `lineage-21.0-ota` ; rien n'est publie avant que
> tous les correctifs s'appliquent. Jamais essaye sur l'unite.
> Android 14 : le vendor stock Android 9 (FCM 3, sepolicy 28.0, VNDK 28) n'est plus pris en charge par AOSP 14 :
> le build doit s'arreter la-dessus, branche gardee pour la mesure.

*English: [README.en.md](README.en.md)*

**Branche `lineage-17.1` : LineageOS 17.1 (Android 10), EXPERIMENTALE, jamais essayee sur l'unite.** Differences
avec la 16.0, construction, CI et canal de mises a jour propre a la 17.1 (une 17.1 ne se met a jour que depuis le
flux `lineage-17.1-ota`) : [docs/LINEAGE-17.1.md](docs/LINEAGE-17.1.md). La suite de ce README decrit l'arbre commun
et son historique sous LineageOS 16.0 (branche `lineage-16.0`, la ROM de tous les jours).

Arbre de device **LineageOS 16.0 (Android 9)** de l'autoradio Jancar UJC201 (`ac8257_demo`, SoC Autochips AC8257,
famille MediaTek MT6761). Une vraie ROM construite depuis les sources LineageOS, pas une GSI.

**Etat : compile par la CI de GitHub (premier build complet le 12/11/2026, zip TWRP : voir
[BUILD.md](docs/BUILD.md#0-sans-pc-de-build--la-ci-de-github)). Essais du 12/11 sur l'unite : menu de
demarrage puis redemarrage en fastboot ; deux causes trouvees et corrigees (montage de `vendor` refuse par fs_mgr,
politique SELinux : [Risques connus](#risques-connus)). **LineageOS demarre** (12/11 au soir, `/init` corrige a la main
par le testeur) : image et tactile en portrait, luminosite inversee, tactile hors ecran sans calibration ; corriges
dans le build `17daf55` (rotation, retroeclairage, calibration au demarrage). Retour du 13/11 (build precedent) : rapide,
adb, MTP, USB hote / peripherique, micro, MCU, applis LibreHU, Geekbench OK ; plantages du noyau (Wi-Fi sans pays :
zero canal scanne, remise a zero du connsys), borne Wi-Fi non vue, Ethernet non pris par Android, video materielle
verte jusqu'a une veille (ARM2 sans le root de LibreHU-service), ecran de verrouillage noir, barre d'etat trop petite.
Build `befe5a3` (13/11) : pays du Wi-Fi d'apres la langue, fonctionnalite Ethernet, root de KernelSU Next accorde
d'office a LibreHU-service, pas d'ecran de verrouillage, barres plus grandes, Aurora Store et LibreHU Helper (MCU Toolkit
retire). Video verte : cause trouvee le 13/11, le HAL `backcar` du vendor ne peut pas ouvrir `/dev/backcardrv` (cree
en 0600 root par ueventd, le system stock posait la regle) ; regle dans `rootdir/ueventd.ac8257.rc` (build suivant `1ec65bc`,
confirme sur l'unite le 13/11 : plus de video verte). Aucun son (trouve par Reo Au In le 13/11) : meme cause,
`/dev/gpios_ioctl` en 0600 root, LibreHU-service ne pouvait pas couper la sourdine de l'ampli (GPIO 166) ; regle ueventd
aux droits du stock (build qui suit le 14/11). Compare au dump SP Flash Tool du stock : il manquait aussi `/dev/di`
(desentrelaceur video, entree CVBS) et les bus `/dev/i2c-0` a `5` (ouverts par le `init.jancar.rc` du system stock ;
LibreHU CarPlay y cherche la puce MFi) : regles ajoutees. Build suivant `96472d7` (13/11) : AudioFX retire (ViPER4Android
le remplace), mise a jour par l'appli installable dans TWRP (block map d'uncrypt), noyau avec batterie pleine sur
secteur (Android voyait 0-1 %) et sans decodeur IR « clavier MCE » (faux clavier physique) ; build `845e87b` : la
touche power de facade rallume l'unite verrouillee (tactile garde actif ecran eteint, resette au rallumage ; en essai) ; en analyse : streaming et
Parametres Bluetooth, AV IN, routage audio, Wi-Fi 5 GHz. Chaque build est publie en [release](https://github.com/LibreHU/android_device_alps_ac8257_demo/releases)
(zip signe) et l'appli Mises a jour de LineageOS s'y met a jour. **Installer : [docs/INSTALL.md](docs/INSTALL.md)**
(vbmeta, flash, mises a jour, depannage) ou la [page du site](https://librehu.github.io/lineageos.html).**

**Point d'acces WPA3** (Android 11+, 23/11/2026) : cette branche le propose (`config_wifi_softap_sae_supported`, overlay
`LibreHUWifiOverlay`) ; le hostapd d'origine (HAL 1.0) ne sait pas le faire : installer d'abord
`librehu_wifi_wpa3_hotspot_twrp.zip` (release `wifi-wpa3-hotspot`, HAL hostapd 1.2, sauvegarde et zip de retour). Sans
le zip, WPA3 est propose mais le point d'acces echoue en WPA3 (WPA2 reste OK). Pas encore essaye (aucun build Android
11+ publie).

## Branches du depot

| Branche | Contenu |
|---|---|
| `twrp` (par defaut) | recovery TWRP de l'UJC201, avec sa CI et ses releases |
| `lineage-16.0` | ROM LineageOS 16.0 (Android 9), celle de tous les jours |
| **`lineage-17.1`** | cette branche : ROM LineageOS 17.1 (Android 10), experimentale ([docs/LINEAGE-17.1.md](docs/LINEAGE-17.1.md)) |

Noyau : [android_kernel_autochips_ac8257_4.9](https://github.com/LibreHU/android_kernel_autochips_ac8257_4.9)
(`rc-4.19.325`, variante `a10-lto32` depuis le 19/11/2026 (`a10` le 18/11) : Linux 4.19.325 + pilotes Autochips portes +
modifications LibreHU, ThinLTO, connectivite integree, **partition boot de 32 Mio** ; un noyau par ROM, la 16.0 garde
`stable-4.9.337` et 10 Mio). Applis : depots `LibreHU-*` de
[LibreHU](https://github.com/LibreHU).

## Approche

L'unite est **Treble** : partition vendor Android 9 separee (`ro.treble.enabled=true`, `ro.vndk.version=28`,
`ro.product.first_api_level=28`), system-as-root. Le manifest framework du `/system` stock est celui d'AOSP : aucun
HAL cote system propre a Jancar ou MediaTek. D'ou, pour la phase 1 :

| Partition | Contenu |
|---|---|
| `system` | **LineageOS 16.0 construit ici** + applis LibreHU (service, launcher, OTA, ViPER4Android, telephone, FM, widgets, BtnRemap, EasySource, Disc, MCU Toolkit, Android Auto, CarPlay) + `mcu_ready` |
| `vendor` | **vendor stock**, lu sur l'unite (`tools/get_vendor_img.sh`) et repris (`BOARD_PREBUILT_VENDORIMAGE`), avec le pilote ViPERFX_RE ajoute (`tools/vendor_add_viper.sh`) ; reste chez vous (2 Gio, propre a l'unite) |
| `boot` | **image de boot de 32 Mio de la CI du noyau LibreHU** `rc-4.19.325` variante `a10-lto32` (`tools/fetch_kernel.sh` -> `prebuilt/boot-librehu-bootmenu.img`, prise telle quelle : `BOARD_PREBUILT_BOOTIMAGE`) : en-tete, ligne de commande et **pied AVB du boot stock**, sans lequel le LK refuse l'image (redemarrage au logo) ; KernelSU Next pour le root, menu de demarrage TWRP / Android / Fastboot. LineageOS ne construit pas de `boot.img` (voir [prebuilt/README.md](prebuilt/README.md)). Partition encore a 10 Mio : le zip la passe d'abord a 32 Mio (`librehu_boot32_twrp.zip` de la release du noyau, inclus), TWRP redemarre et le zip se reinstalle tout seul |
| `dtbo`, `vbmeta`, `lk`, `tee`... | stock, non modifies |
| `recovery` | TWRP (branche `twrp`) ; LineageOS n'en construit pas (`TARGET_NO_RECOVERY`), rien ne l'ecrit |

LineageOS 16.0 est la seule version de LineageOS de meme niveau qu'Android 9 : VNDK 28 et politique SELinux 28.0
correspondent au vendor stock, sans couche de compatibilite.

### Ce que l'arbre contient

| Fichier | Role |
|---|---|
| `BoardConfig.mk` | architecture (Cortex-A53, arm64 + arm), boot (en-tete v1, adresses du stock), partitions (table eMMC du noyau #72), vendor prebuilt, VNDK, politique audio XML du vendor (`USE_XML_AUDIO_POLICY_CONF`, comme le stock ; sinon la configuration de l'emulateur goldfish), pile Bluetooth d'autoradio (`bluetooth/`), `SKIP_BOOT_JARS_CHECK` (le paquet `com.autochips.*` d'`autochips.jar` n'est pas dans la liste blanche d'AOSP) |
| `lineage_ac8257_demo.mk`, `AndroidProducts.mk`, `vendorsetup.sh` | produit `lineage_ac8257_demo`, **userdebug seulement** (en user : SELinux toujours enforcing, adb avec autorisation, domaines permissifs refuses) (profil telephone : modem 4G), empreinte du vendor stock ; **adb sans autorisation des le demarrage et `adb root` autorise, a chaque build** (`WITH_ADB_INSECURE` de LineageOS : `ro.adb.secure=0`, `persist.sys.usb.config=adb` ; `persist.sys.root_access=2` ; userdebug et eng seulement, voir « Installer ») |
| `device.mk` | 1280 x 720 a 160 dpi (`wm size` du stock), proprietes du stock, overlays, paquets ; **journaux persistants a chaque build** (`persist.logd.logpersistd=logcatd` + `logpersist.start` : tous les tampons de logcat dans `/data/misc/logd/`, 256 fichiers de 1 Mio au plus) ; ECNR des appels active comme sur le stock ; `PRODUCT_BOOT_JARS += autochips` |
| `overlay/` | barre de navigation a l'ecran, pas de luminosite auto, paysage fixe, ecran toujours allume ; **partage de connexion USB d'un telephone Android** pris comme reseau filaire (`config_ethernet_iface_regex` = `(eth\|usb)\d+` : Android 9 ne prend que `eth\d`, Linux nomme `usb0` ce partage ; zip `usb-tethering` pour le stock) ; **profils Bluetooth d'une voiture** (`packages/apps/Bluetooth` : HFP client relie a Telecom, A2DP sink, AVRCP controleur, PBAP et MAP client ; roles de telephone coupes), ceux de la voiture de reference d'Android 9 (`packages/services/Car`) |
| `bluetooth/libldacdec/` | **musique Bluetooth en LDAC** (en plus d'AAC et SBC) : `libldacBT_dec.so`, le decodeur que la pile A2DP sink d'Android 10 charge et que Sony n'a jamais publie, construit a partir de libldacdec (retro-ingenierie, licence Apache-2.0 declaree par son paquet Arch, pas de fichier LICENSE en amont) et d'une couche d'adaptation LibreHU (API complete, trames verifiees, niveau 32 bits corrige) ; teste sur PC contre l'encodeur de Sony et par fuzzing (`README.LibreHU.md`) |
| `bluetooth/bdroid_buildcfg.h` | pile Bluetooth (`BOARD_BLUETOOTH_BDROID_BUILDCFG_INCLUDE_DIR`) : l'autoradio se declare comme une **voiture** (classe d'appareil `0x240420` : Audio + Rendering, Audio/Video, « Car audio » ; par defaut smartphone) et l'A2DP sink est compile (`BTA_AV_SINK_INCLUDED`, faux par defaut : sans lui pas d'enregistrement SDP « Audio Sink ») |
| `mcu_ready/` | service natif : envoie `PC_READY` au MCU Jancar (`/dev/ttyS1`) des le demarrage (`on init`), jusqu'a sa reponse. **Indispensable** : sans lui le MCU coupe le SoC une dizaine de secondes apres le demarrage (sur le stock c'est `com.jancar.services` qui l'envoie) |
| `librehu/` | applis LibreHU **toutes dans `/system/priv-app`** (comme le demande LibreHU-service : `SET_TIME`, Bluetooth, demarrage fiable), avec la liste blanche de leurs permissions privilegiees `privapp-permissions-librehu.xml` (LineageOS impose `ro.control_privapp_permissions=enforce` : une permission manquante fait planter `system_server` au demarrage ; `check_privapp.py`, lance par `fetch_apks.sh`, verifie chaque APK) : **LibreHU-service** (`latest-main`), **LibreHU Launcher** edition `librehu-service` (seul ecran d'accueil, remplace Trebuchet), **LibreHU Apps / OTA** (`latest-main`) ; APK telecharges par `fetch_apks.sh`, signature d'origine gardee : l'appli OTA les met ensuite a jour comme sur la ROM stock. **ViPER4Android LibreHU** 2.1.2 (`latest-librehu-service`). Aussi : **telephone**, **radio FM**, **widgets** et **BtnRemap** (edition `librehu-service`), **EasySource**, **Disc**, **MCU Toolkit** (`latest-main`), **Android Auto** (Open Headunit LibreHU, `latest-main`) et **CarPlay** (xcertplay LibreHU, `latest-master`) ; un APK absent est ignore. Toutes signees avec la cle LibreHU : l'appli OTA les met a jour. **Bibliotheques natives** (`native_libs.py`, lance par `fetch_apks.sh`) : Android 9 ne les extrait jamais pour une appli systeme, et le build recompresserait un APK aux bibliotheques compressees, ce qui retire sa signature v2 (PackageManager le refuserait) ; un tel APK (Android Auto) est donc installe tel quel et ses bibliotheques extraites dans `/system/priv-app/<appli>/lib/arm64/` ; une appli 32 bits seulement (FM) est precompilee pour arm (`LOCAL_MULTILIB := 32`). `ksunext/` : **gestionnaire KernelSU Next v3.4.2** (version figee sur l'API du noyau, empreinte verifiee par `fetch_apks.sh`), garde dans `/system/etc/librehu/` et installe dans `/data/app` au premier demarrage par `librehu_ksunext` : le noyau ne reconnait son gestionnaire que la (`throne_tracker.c`), jamais en appli systeme |
| `librehu/permissions/`, `librehu/boot/librehu_grants.sh` | **Toutes les autorisations aux applis LibreHU, sans aucune demande** (applis d'autoradio : Android Auto, CarPlay et le service demarrent sans ecran visible). Premier demarrage : `default-permissions-librehu.xml` (`/system/etc/default-permissions/`, lu par Android 9 et 10 avant le demarrage des applis) et l'acces aux notifications de `config_defaultListenerAccessPackages` (overlay). Puis a chaque demarrage, `librehu_grants` (root, `sys.boot_completed`) pour `org.librehu.*`, ViPER4Android et MCU Toolkit : toutes les permissions dangereuses demandees (applis mises a jour comprises), superposition, reglages, installation, VPN et capture d'ecran sans demande, execution en arriere-plan, pas d'economie de batterie, acces aux notifications, services d'accessibilite (BtnRemap), administrateur (Android Auto), LibreHU Launcher ecran d'accueil par defaut et son economiseur d'ecran choisi tant qu'aucun autre ne l'est (Trebuchet reste en secours). Journal : `logcat -s LibreHU-Grants` |
| `proprietary-files.txt`, `extract-files.sh`, `setup-makefiles.sh` | fichiers proprietaires cote `/system` repris du stock V1.151R6 : interfaces HIDL Autochips (camera de recul, AVM, affichage rapide, iAP2, audio ATC...), `autochips.jar` (BOOTCLASSPATH, epingle par SHA-1) et ses bibliotheques JNI, `libusbdvr.so`. Ils sont dans le depot [android_vendor_jancar_ac8257_demo](https://github.com/LibreHU/android_vendor_jancar_ac8257_demo) (branche `lineage-16.0`, clone par le manifest local) ; `extract-files.sh` ne sert que pour un autre firmware |
| `tools/get_vendor_img.sh` | lit la partition vendor de l'unite (lecture seule) |
| `tools/vendor_add_viper.sh` | ajoute a l'image vendor locale (debugfs, copie `vendor.img.orig` gardee) le pilote [ViPERFX_RE](https://github.com/likelikeslike/ViPERFX_RE) v2.1.2 (module officiel, SHA-256 verifie) : `libv4a_re.so` dans `/lib[64]/soundfx` et l'effet `v4a_standard_re` dans `/etc/audio_effects.xml`, comme le zip `viper4android-re` de LibreHU-flashablesZips. Dans vendor car sous Android 9 Treble les effets sont charges par le HAL audio du vendor, qui ne peut pas charger de bibliotheque de `/system` |
| `tools/fetch_viper.sh` | pilote [ViPERFX_RE](https://github.com/likelikeslike/ViPERFX_RE) v2.1.2 (module officiel, SHA-256 verifie, version de l'appli ViPER4Android de la ROM) dans `prebuilt/viper` (non versionne) : le zip TWRP l'installe ou le met a jour dans `/vendor/lib[64]/soundfx` et le declare dans les `audio_effects` de vendor (sauf `/sdcard/LibreHU/no-viper`, cree par le zip `viper4android-re-restore`) ; repris par `tools/vendor_add_viper.sh` |
| `tools/fetch_kernel.sh` | noyau LibreHU `rc-4.19.325` variante `a10-lto32` (`Image.gz-dtb_a10-lto32`, images de boot de 32 Mio, Wi-Fi / BT / GPS / FM integres : pas de modules) et le zip de migration `librehu_boot32_twrp.zip` (`prebuilt/boot32/`) depuis la release `latest-rc-4.19.325` (`tools/fetch_kernel.sh stable-4.9.337` pour le 4.9 ; empreintes de GitHub verifiees, noyau de l'image = celui des modules) ; non versionnes. Ajoute **`androidboot.selinux=permissive`** a la ligne de commande de l'en-tete des images de boot (seul champ modifie, pied AVB garde) : sans lui l'init de LineageOS passe en enforcing (`BOARD_KERNEL_CMDLINE` ne sert pas avec une image prebuilt, le LK n'ajoute rien) ; `LIBREHU_SELINUX=enforcing tools/fetch_kernel.sh` pour ne pas l'ajouter |
| `tools/patch_lineage_sources.sh` | corrige les sources LineageOS apres chaque `repo sync` : rotation de la dalle et du tactile (SurfaceFlinger, InputReader) et retroeclairage inverse (LightsService), fichiers de `tools/lineage-patches` ; et, sans quoi l'init redemarrait en fastboot : `fs_mgr_is_device_unlocked()` voit l'unite deverrouillee sauf `vbmeta.device_state=locked` (le LK Jancar annonce `green` meme deverrouille, fs_mgr refusait alors de monter `vendor`) ; retire `genfscon fuseblk` de `device/lineage/sepolicy` (conflit avec la politique SELinux du vendor Jancar) ; `--check` dit seulement s'il reste a faire |
| `tools/vendor_add_conn_modules.sh` | met ces modules dans `/lib/modules` de l'image vendor locale (debugfs, droits et contexte SELinux de l'original, marqueur `.librehu_conn`, copie `vendor.img.orig` gardee) : le noyau LibreHU refuse ceux du vendor stock (CRC des symboles differents), comme le font les zips `kernel-stable` sur l'unite |
| `sepolicy/private/` | domaine SELinux de `mcu_ready` (cote system, `BOARD_PLAT_PRIVATE_SEPOLICY_DIR`) : sans lui, l'init d'Android 9 **refuse de lancer le service, meme en permissif** (« has incorrect label or no domain transition », `init/service.cpp`), PC_READY ne part pas et le MCU coupe le SoC une dizaine de secondes apres le demarrage ; meme chose pour `librehu_ksunext`. Les deux domaines sont **permissifs** a eux seuls (`permissive`, refuse en build user) : PC_READY part meme si SELinux passait en enforcing (`/dev/ttyS1` est un type de la politique vendor, que la politique system ne peut pas nommer) ; type `librehu_gpio_device` de `/dev/gpios_ioctl`, ouvert a LibreHU-service (`priv_app`), en vue du mode enforcing |
| `config.fs`, `BOARD_ROOT_EXTRA_FOLDERS` | points de montage du stock a la racine de `system` : `/jancar` (0755 root:root, partition `jancar` du fstab du vendor) et `/avm` (0775 root:system). Sans `/jancar`, `fs_mgr` ne peut pas monter la partition (racine en lecture seule), `mount_all` echoue et init ne lance pas la classe `main` (zygote) : Android ne demarre pas. Reperes par Reo Au In. `/protect_f` et `/protect_s` (vides ici) : pour un autre autoradio dont le vendor monterait ces partitions a la racine. Un dossier encore inconnu ne bloque plus : `tools/lineage-patches/system_core` saute la partition et le dit dans le journal. `/vendor` est cree par le build |
| `rootdir/etc/init/librehu.rc` | valeurs `persist` du stock qu'un `/data` vide n'a pas (getprop du stock, rapport LibreHU Helper) : `persist.vendor.connsys.chipid` mis a `0x8257` a `early-boot` s'il vaut `-1` (build.prop du vendor) ou `0x0000`, avant le lancement de `wmt_loader` (Wi-Fi) ; propriete vendor de l'ECNR alignee sur la persist |
| `rootdir/etc/fstab.ac8257` | fstab du vendor stock |

## Compiler from scratch

**Guide detaille pas a pas** (conteneur LXC Proxmox, Ubuntu 20.04, sources, fichiers de l'unite, build
des images, installation, mises a jour, depannage) : [docs/BUILD.md](docs/BUILD.md). Resume ci-dessous.

### 1. Machine
- Linux x86-64 ; **Ubuntu 18.04 ou 20.04** conseille (LineageOS 16.0 date de ces versions ; sur plus recent, Python 2
  et quelques reglages sont necessaires).
- **Environ 200 Go libres** (sources + sortie), **16 Go de RAM** conseilles (moins = plus lent ; activer zram), SSD.
  Le wiki LineageOS donne 200 Go des la 17.1 ([guide de build](https://wiki.lineageos.org/devices/s2/build/)).
- La CI GitHub gratuite ne suffit pas (14 Go de disque, 6 h par job) : build sur un PC ou un runner auto-heberge.

```bash
sudo apt install bc bison build-essential ccache curl flex g++-multilib gcc-multilib git gnupg gperf \
  imagemagick lib32ncurses5-dev lib32readline-dev lib32z1-dev liblz4-tool libncurses5 libncurses5-dev \
  libsdl1.2-dev libssl-dev libxml2 libxml2-utils lzop pngcrush rsync schedtool squashfs-tools xsltproc zip \
  zlib1g-dev python2 unzip adb
# Le build d'Android 9 appelle "python" = Python 2
sudo ln -sf /usr/bin/python2 /usr/local/bin/python
mkdir -p ~/bin && curl -o ~/bin/repo https://storage.googleapis.com/git-repo-downloads/repo && chmod a+x ~/bin/repo
export PATH=~/bin:$PATH
git config --global user.name "Votre nom" && git config --global user.email "vous@exemple.com"
```

### 2. Sources LineageOS 16.0 + cet arbre
```bash
mkdir -p ~/android/lineage && cd ~/android/lineage
repo init -u https://github.com/LineageOS/android.git -b lineage-16.0 --depth=1
mkdir -p .repo/local_manifests
cat > .repo/local_manifests/ujc201.xml <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<manifest>
  <project name="LibreHU/android_device_alps_ac8257_demo" path="device/alps/ac8257_demo"
           remote="github" revision="lineage-16.0" />
  <project name="LibreHU/android_vendor_jancar_ac8257_demo" path="vendor/jancar/ac8257_demo"
           remote="github" revision="lineage-16.0" />
</manifest>
EOF
repo sync -c -j"$(nproc)" --no-tags --no-clone-bundle
```

### 3. Fichiers de l'unite et applis LibreHU
L'unite sous TWRP (adb root) ou sous la ROM stock avec root, branchee en USB :
```bash
device/alps/ac8257_demo/tools/get_vendor_img.sh      # -> vendor/jancar/ac8257_demo/vendor.img (2 Go, reste local)
device/alps/ac8257_demo/tools/vendor_add_viper.sh    # pilote ViPERFX_RE dans cette image (sudo apt install e2fsprogs)
device/alps/ac8257_demo/tools/fetch_kernel.sh        # noyau LibreHU 4.19 a10-lto32 : images de boot 32 Mio + zip boot32 (prebuilt/)
device/alps/ac8257_demo/tools/fetch_vulkan.sh        # paquet Vulkan (prebuilt/gpu) : obligatoire, ecran noir sans lui avec ce noyau
device/alps/ac8257_demo/tools/fetch_viper.sh         # pilote ViPERFX_RE du zip TWRP (prebuilt/viper)
device/alps/ac8257_demo/tools/vendor_add_conn_modules.sh  # ces modules dans l'image vendor (Wi-Fi, BT, GPS, FM)
cd device/alps/ac8257_demo
# fichiers proprietaires de /system : deja dans le depot vendor (manifest local) ; autre firmware que V1.151R6 :
# ./extract-files.sh (depuis l'unite, adb) ou ./extract-files.sh ~/stock (docs/BUILD.md, etape 5)
librehu/fetch_apks.sh                                # derniers APK LibreHU (toutes les applis de la ROM) + gestionnaire KernelSU Next
cd ~/android/lineage
```

### 4. Build
```bash
export LC_ALL=C USE_CCACHE=1 CCACHE_EXEC=/usr/bin/ccache && ccache -M 50G
source build/envsetup.sh
lunch lineage_ac8257_demo-userdebug
mka systemimage bootimage vendorimage
```
Resultat dans `out/target/product/ac8257_demo/` : `system.img`, `boot.img` (image de la CI du noyau LibreHU, pied AVB
stock, `androidboot.selinux=permissive`), `vendor.img` (votre vendor avec ViPERFX_RE et les modules de ce noyau).
**Pas de zip** : LineageOS 16.0 refuse d'en faire un pour un appareil non A/B sans recovery
(`ota_from_target_files.py`), et l'arbre garde TWRP comme recovery (detail : [docs/BUILD.md](docs/BUILD.md), etape 6).

### 5. Installer
Rien n'est automatise. Avant tout :
1. **Sauvegarde complete** : SP Flash Tool (readback) avec le scatter stock, et sauvegarde TWRP de `system`,
   `vendor`, `boot`, `data`. Garder aussi `para` (`dd if=/dev/block/by-name/para of=...`).
2. **vbmeta**, une seule fois, a la main (jamais fait par ces outils), **avec les deux options** :
   `fastboot --disable-verity --disable-verification flash vbmeta vbmeta.img` (vbmeta stock : sauvegarde, ou
   `images/vbmeta.img` d'un rapport LibreHU Helper). Le vbmeta stock **chaine la partition `system`** (cle Jancar) et
   le `system.img` de LineageOS n'a pas le pied AVB attendu : avec `--disable-verity` seul, le LK et l'init (montage de
   vendor) s'arretent sur `ERROR_INVALID_METADATA` de libavb, fatal meme deverrouille, et l'unite redemarre au logo
   sans aucun journal. `--disable-verification` fait ignorer la chaine. Deja passe avec `--disable-verity` seul (noyau
   LibreHU sous stock) : le refaire avec les deux (detail : [docs/BUILD.md](docs/BUILD.md), etape 8).
3. Sous TWRP : *Wipe > Format Data* (LineageOS ne demarre pas sur les donnees de la ROM stock), puis
   `adb reboot bootloader` et `fastboot flash` de `system.img`, `boot.img` et `vendor.img`, **les trois** : le vendor a
   les modules du noyau LibreHU (le noyau stock les refuse) et seul ce `boot.img` met SELinux en permissif.
4. Retour arriere : restaurer la sauvegarde TWRP (ou SP Flash Tool).

Root : LineageOS 16.0 ne donne le root qu'a adb ; plusieurs fonctions de LibreHU-service en ont besoin (comme sur le
stock). Le noyau LibreHU contient KernelSU Next ; son gestionnaire (v3.4.2) est **installe tout seul** dans `/data/app`
une fois Android demarre (journal : `logcat -s LibreHU-KSU`). L'ouvrir, puis onglet Superuser : autoriser
LibreHU-service (KernelSU ne pose pas de question). Avec le noyau stock, ajouter Magisk.

adb : **actif et sans autorisation des le premier demarrage**, a chaque build userdebug ou eng (celui de
[docs/BUILD.md](docs/BUILD.md)) ; en `user`, Android 9 exige toujours l'autorisation (`ALLOW_ADBD_NO_AUTH`).
`adb root` est autorise par defaut (*Options pour les developpeurs > Debogage root* sur « ADB uniquement »,
`persist.sys.root_access=2`) ; adbd demarre en shell, `adb root` est a taper une fois par demarrage. Attention : toute
personne qui branche un ordinateur sur l'USB de l'unite obtient un shell, puis le root, sans confirmation a l'ecran.
Le remettre sur « Desactive » dans les reglages ferme le root (valeur gardee dans `/data`).

Journaux : `logcat` de tous les tampons enregistre en continu dans `/data/misc/logd/` (garde apres un redemarrage,
256 Mio au plus). Lecture en root : `adb root` puis `adb pull /data/misc/logd`, ou `su -c 'cat /data/misc/logd/logcat*'`.
Journal du noyau du demarrage precedent : `/proc/last_kmsg` (docs/BUILD.md, Depannage).

USB : le transfert de fichiers avec un ordinateur (MTP) est **desactive par defaut** par LibreHU-service (reglage
Avance -> Autochips) ; LineageOS a le `MtpReceiver` de MediaProvider, le serveur MTP demarre donc seul une fois le
reglage active (sur la ROM stock, c'est le service qui le demarre).

## Roadmap

1. **Arbre de depart** — ✅ cette branche (20/10/2026).
2. **Premier build** — ✅ 12/11/2026, par la CI (`system`, `boot` ; le vendor reste celui de l'unite). **Premier
   demarrage** sur vendor stock + noyau LibreHU, a essayer : ecran, tactile, adb, Wi-Fi,
   Bluetooth, GPS (modules du noyau LibreHU dans vendor), audio (HAL ATC du vendor), MCU (`mcu_ready` puis LibreHU-service).
3. **Fonctions autoradio** avec les applis LibreHU : MCU / CAN, touches au volant, radio FM, camera de recul et AVM,
   AV-in, telephone (RIL MediaTek `c6m_1rild` avec la telephonie AOSP), Android Auto / CarPlay.
4. **Politique SELinux** du device : domaine de `mcu_ready` fait (09/11/2026, indispensable pour qu'init le lance) ;
   ensuite ses regles et celles des applis, puis le mode enforcing (aujourd'hui permissif, comme le stock).
5. **Noyau LibreHU** a la place du noyau stock, root (KernelSU Next) — dans l'arbre depuis le 01/11/2026 ; depuis le
   09/11/2026, `boot.img` est l'image de la CI du noyau (pied AVB stock), modules de connectivite dans vendor, a tester.
6. **Fichiers proprietaires de `/system`** dans un depot vendor — ✅ 09/11/2026 : interfaces HIDL Autochips,
   `autochips.jar` desodexe (`PRODUCT_BOOT_JARS`) et ses JNI ([android_vendor_jancar_ac8257_demo](https://github.com/LibreHU/android_vendor_jancar_ac8257_demo)), compile (12/11/2026).
7. **Builds publies** (images) et mis a jour par l'appli OTA. Zip flashable : ✅ installateur TWRP propre a LibreHU
   (`tools/make_flashable_zip.py`, zip fait par la CI ; LineageOS 16.0 n'en fait pas pour un appareil non A/B sans
   recovery). Publication et mise a jour par l'appli OTA : a faire.
   Le zip retire aussi, par principe de confiance zero, toutes les applis de `/vendor/app` (Jancar, Autochips,
   MediaTek, tiers), le RRO MediaTek de `framework-res`, l'ECNR uVoice des appels (bibliotheques a licence avec client
   HTTP) et `/jancar/oem/app`, apres sauvegarde relue dans `LibreHU/backup/vendor-cleanup-<date>` de la memoire interne
   avec un `README.md` en anglais (pourquoi) et `restore.sh` (retour) ; `LibreHU/keep-vendor-apps` l'evite
   (`tools/flashable/vendor-cleanup/`, 23/11/2026).
   A la place de l'ECNR uVoice, le zip pose l'**ECNR WebRTC de LibreHU** (annulation d'echo AEC3 / AECM, reduction de
   bruit, gain automatique des appels Bluetooth ; source `native/ecnr-webrtc` de LibreHU-flashablesZips, release
   `ecnr-webrtc` prise par `tools/fetch_ecnr.sh`) : meme nom `libEcnrForCustomer.so`, dans chaque dossier `lib` / `lib64`
   de vendor qui a `libecnrhelper.so` (le point d'accroche du HAL audio ; un vendor ancien sans lui n'est pas touche) ;
   original encore en place sauvegarde une fois dans `LibreHU/backup/ecnr-orig` ; reglages dans LibreHU-service (Audio >
   Microphone) ; retour par le zip `ecnr-webrtc-restore`, qui cree `LibreHU/no-ecnr-webrtc` (le zip de la ROM ne la remet
   plus).

## Risques connus

**Veille ratee quand le reseau par defaut disparait (corrige le 01/12/2026, LibreHU-service#4).** Quand le reseau par
defaut (Wi-Fi, partage de connexion USB du telephone, 4G) disparait sans remplacant, `ConnectivityService` tient un
verrou de reveil (`ensureNetworkTransitionWakelock`) pendant `config_networkTransitionTimeout`, 60 s dans AOSP : la
veille coupe les radios, le SoC ne dormait plus avant les 40 s de la MCU et LibreHU-service eteignait l'unite. La
ROM met 1 s (RRO `overlay-rro/LibreHUConnectivityOverlay`, module Connectivity).

Essais des builds de la CI du 12/11/2026 (zip TWRP, vbmeta avec les deux options) : menu de demarrage, puis l'unite
redemarre en fastboot, deux fois. L'init de LineageOS rencontrait deux erreurs fatales, trouvees hors de l'unite dans
les sources ; son `LOG(FATAL)` redemarre en bootloader (`system/core/init/log.cpp`).

1. **Montage de `vendor` (premiere etape de l'init, avant SELinux).** Le LK de Jancar annonce
`androidboot.verifiedbootstate=green` meme deverrouille (getprop de l'unite sous le stock) ; avec le drapeau
`VERIFICATION_DISABLED` de vbmeta, il ne passe meme aucun `androidboot.vbmeta.*` (libavb saute `avb_append_options`). fs_mgr de LineageOS ne croit l'unite deverrouillee qu'en `orange` (`fs_mgr_is_device_unlocked`,
`system/core/fs_mgr/fs_mgr.cpp`). Or `fastboot --disable-verity --disable-verification` modifie les drapeaux de
l'en-tete de vbmeta, couverts par son empreinte (`external/avb/libavb/avb_vbmeta_image.c`) : libavb rend
`ERROR_VERIFICATION`, que fs_mgr refuse sur une unite qu'il croit verrouillee (`fs_mgr_avb.cpp`). `vendor` (fstab du
DT, `wait,avb`) ne se monte pas et l'init s'arrete sur `Failed to mount required partitions early`
(`system/core/init/init.cpp`) ; confirme par la console de l'essai (`console-ramoops` : `ERROR_VERIFICATION isn't
allowed when the device is LOCKED`, puis `Failed to mount required partitions early`). Le system stock demarre avec
ce meme vbmeta : son init ne fait pas ce refus. Corrige le 12/11 (nuit) : `tools/patch_lineage_sources.sh` fait voir
l'unite deverrouillee a `fs_mgr_is_device_unlocked()`, sauf `vbmeta.device_state=locked` explicite du LK (un vbmeta
qui ne se verifie pas n'arrive a l'init que si le LK l'a accepte) ; `BoardConfig.mk` arrete le build sans ce
correctif.

2. **Politique SELinux (juste apres).** LineageOS
etiquette `fuseblk` en `vfat` (`device/lineage/sepolicy/common/private/genfs_contexts`), la politique du vendor Jancar
en `sdcardfs` ; `secilc`, lance par l'init pour compiler la politique system + vendor, refuse ces deux `genfscon`
(`Found conflicting genfscon rules`, `libsepol/cil/src/cil_post.c` d'Android 9), l'init s'arrete sur
`Unable to load SELinux policy` et son `LOG(FATAL)` redemarre en bootloader (`system/core/init/log.cpp`). Corrige le
12/11 : `tools/patch_lineage_sources.sh` retire la ligne LineageOS apres `repo sync` (la politique compile alors avec
le vendor stock), `BoardConfig.mk` arrete le build si elle est encore la. Les autres fichiers fusionnes au demarrage
(`property_contexts`, `hwservice_contexts`, `seapp_contexts`) n'ont aucun doublon avec le vendor stock. Build
`8a3241e` ([CI du 12/11](https://github.com/LibreHU/android_device_alps_ac8257_demo/actions/runs/43296986221)) : sa politique, relue dans l'image `system` du zip, compile avec celle du vendor stock
(`secilc`, memes options que l'init) ; il s'arretait encore sur le point 1.

Build avec les deux correctifs : a essayer.

Premier essai d'un testeur (Reo Au In, 08/11/2026, build de la branche du 07/11) : Android demarre puis l'unite
redemarre au bout d'une dizaine de secondes ; pas de journal. Cause la plus probable : l'identifiant de puce Wi-Fi
`0x0000` d'un `/data` vide (plus bas). Corrige ici depuis (09/11), a reessayer :
- **`mcu_ready` jamais lance** (pas de domaine SELinux, voir `sepolicy/`) : sans PC_READY, le MCU coupe le SoC (10 s
  apres une sortie de veille, 15 min au demarrage a froid : `docs/mcu_firmware.md` de MCU-tools-app, section 5).
  Depuis le 09/11 (nuit), `mcu_ready` attend la reponse du MCU a PC_READY (acquittement `C0 1F` ou version `0A`) et
  non la premiere trame venue (le MCU relaie les trames du boitier CAN sans PC_READY), renvoie toutes les secondes,
  et ecrit aussi dans le journal du noyau (`dmesg | grep mcu_ready`) ;
- **`boot.img` de LineageOS sans pied AVB** : refuse par le LK (redemarrage au logo) ; c'est maintenant l'image de la
  CI du noyau ;
- **applis LibreHU dans `/system/app`** : sans leurs permissions privilegiees (heure, Bluetooth, widgets...) ; toutes
  en `/system/priv-app` avec leur liste blanche ;
- **`/jancar` et `/avm` absents de la racine** (vus par Reo Au In, qui les avait ajoutes a la main) : sans `/jancar`,
  `mount_all` echoue et init ne lance ni zygote ni le reste de la classe `main` ; crees par le build depuis le 09/11.
- **SELinux en enforcing** (trouve a l'audit du 09/11 au soir) : avec l'image de boot prebuilt, la ligne
  `androidboot.selinux=permissive` de `BoardConfig.mk` ne servait plus et le LK ne l'ajoute pas ; l'init de LineageOS
  userdebug passait donc en enforcing, `mcu_ready` (sans regles) ne pouvait pas ouvrir `/dev/ttyS1` et le MCU coupait
  le SoC. Corrige : `tools/fetch_kernel.sh` l'ajoute a l'en-tete des images de boot, et `mcu_ready` / `librehu_ksunext`
  sont des domaines permissifs. A verifier au demarrage : `adb shell getenforce` = `Permissive`.
- **vbmeta : `system` chaine** (audit du 09/11, nuit) : le vbmeta stock contient `chain recovery`, `chain system`,
  `hashtree vendor`, `hash dtbo` et `hash boot`. Le LK et l'init de LineageOS suivent la chaine de `system` et lisent
  le vbmeta du pied AVB de la partition ; celui de LineageOS n'en a pas (`BOARD_AVB_ENABLE := false`) :
  `ERROR_INVALID_METADATA`, fatal meme deverrouille (`external/avb/libavb/avb_slot_verify.c` d'Android 9,
  `result_should_continue` ; `system/core/fs_mgr/fs_mgr_avb.cpp`). Avec `--disable-verity` seul, le demarrage
  dependait donc de restes du system stock en fin de partition. Corrige : `fastboot --disable-verity
  --disable-verification` (etape 5 ci-dessus), ce que faisait aussi le vbmeta « flags 3 » de Reo Au In.
- **Liste blanche des permissions privilegiees en `enforce`** (audit du 09/11, nuit) : LineageOS impose
  `ro.control_privapp_permissions=enforce`, ou une seule permission privilegiee manquante fait planter system_server a
  chaque demarrage ; le stock est en `log`. Remis a `log` (`lineage_ac8257_demo.mk`, avant les `inherit-product` pour
  passer devant LineageOS).
- **Proprietes du `default.prop` du vendor** (audit du 09/11, nuit) : `ro.zygote` et `ro.vndk.version` viennent du
  `default.prop` du vendor stock ; reprises cote system par securite, et `persist.sys.usb.config=adb` dans le `build.prop` du
  system pour garder adb quoi que pose le vendor (`device.mk`).

Reo Au In a aussi repare son zip du 07/11 a sa facon (vbmeta non signe ecrit par le zip, pied AVB et drapeau de
premier montage retires, arbre de hachage de vendor reconstruit, `fpsgo.ko` coupe) : ce depot garde ses regles
(vbmeta jamais ecrit par les outils, `fastboot --disable-verity --disable-verification` a la main ; image de boot de la
CI avec le pied AVB du stock) ; `fpsgo.ko` du stock est refuse par le noyau LibreHU sans autre effet (docs/STABLE.md du
noyau).

Toujours ouverts :
- **Wi-Fi : identifiant de puce `0x0000`** : sur un `/data` vide (Format Data), le noyau `stable-4.9.337` repondait 0
  a la demande d'identifiant de `wmt_loader`, qui l'enregistre dans `persist.vendor.connsys.chipid` ; le pilote Wi-Fi
  demarre alors avec une puce 0 et l'unite redemarre en boucle des que le Wi-Fi s'allume (constate par Reo Au In,
  repare chez lui par `setprop persist.vendor.connsys.chipid 0x8257`). Depuis le 09/11, `rootdir/etc/init/librehu.rc`
  pose `0x8257` a `early-boot` (avant `wmt_loader`, quel que soit le noyau) et remplace un `0x0000` deja enregistre ;
  correctif du noyau (la demande d'identifiant sonde d'abord le consys, sinon 0x8257) dans `stable-4.9.337` depuis le
  13/11/2026 (branche de test `test-wifi-chipid` fusionnee).
- **`autochips.jar`** (09/11) : sur le stock, les classes Autochips sont dans `/system/framework/autochips.jar` (dans
  le `BOOTCLASSPATH`) ; sans lui, LibreHU-service ne peut pas rendre l'affichage a Android apres l'ARM2 (video
  materielle verte : cameras, AV-in) ni lire les reglages Autochips. Desodexe de `boot-autochips.vdex` (stock
  V1.151R6) dans le depot [android_vendor_jancar_ac8257_demo](https://github.com/LibreHU/android_vendor_jancar_ac8257_demo)
  (branche `lineage-16.0`, manifest local ci-dessus), epingle dans `proprietary-files.txt`, `PRODUCT_BOOT_JARS +=
  autochips` (`device.mk`), avec ses bibliotheques JNI (`lib{,64}/lib{atcavm,atcvobsub,dvr,logo,metazone}_jni.so`)
  et `libusbdvr.so` (dependance de `libdvr_jni.so`), dans `proprietary-files.txt` et le depot vendor comme les
  interfaces HIDL. **Compile (12/11/2026), pas encore essaye** (attendu : `echo $BOOTCLASSPATH` contient `autochips.jar`,
  LibreHU-service trouve `AtcMetazone`, `AtcLogo`, `BackCar`, sans `ClassNotFoundException` ni
  `UnsatisfiedLinkError`).
- **Autres valeurs `persist` d'un `/data` vide** : tirees du `getprop` d'un stock (rapport LibreHU Helper du
  04/11/2026, 415 proprietes `persist`, dont 331 viennent du `build.prop` du vendor stock, garde ici). Reprises :
  `connsys.chipid` et l'ECNR des appels (`persist.audiohal.third_ecnr_lib.enable=1`). Laissees : gain du micro (remis
  par LibreHU-service), `persist.sf.hwrotation=90` (le SurfaceFlinger d'AOSP ne lit que `ro.sf.hwrotation`, l'ecran est
  en 1280 x 720 rotation 0 sur le stock), AEE (`persist.vendor.mtk.aee.mode=4`... : sens non verifie), qualite d'image
  `persist.vendor.sys.pq.*` et couleurs `persist.sys.rgb.*` (lecteurs inconnus sans les fichiers du vendor), proprietes
  des applis Jancar et de leur pile Bluetooth, choix de l'utilisateur (voiture, langue, fuseau) et
  `persist.netd.stable_secret` (propre a chaque unite).
- **Son des appels Bluetooth** : cause trouvee (journaux du 25/11/2026), correctif n° 14 de
  `tools/patch_lineage_sources.sh`, a confirmer sur l'unite. Telecom d'AOSP met l'appel HFP en `MODE_IN_CALL` : le HAL
  audio Autochips ouvre alors la voix d'un modem que l'unite n'a pas (`SpeechDriverDummy` « modem not ready ») et rien
  ne passe. Le stock garde l'appel en `MODE_IN_COMMUNICATION` et son appli Bluetooth envoie les cles du HAL
  `atc_hfp_set_sampling_rate`, `atc_hfp_enable` et `atc_hfp_volume` au lieu des `hfp_*` d'AOSP. L'appli Bluetooth
  corrigee fait de meme (`ro.librehu.hfp_atc_keys=bluetooth`, `device.mk`). Reste a voir : un appel en conference
  (deux appels fusionnes), qui n'a pas de mode VoIP dans l'API de Telecom.

- **RIL** : modem MediaTek integre au SoC des cartes « +4G » (`ro.vendor.mtk_ril_mode=c6m_1rild`, `mtk-ril.so`) avec
  la telephonie AOSP de LineageOS. `librehu_modem` (`librehu/boot/`) lit `/sys/kernel/ccci/md_en` au demarrage : sans
  modem, `ro.radio.noril=1` (appareil Wi-Fi seul, plus d'ANR de l'appli Telephone) ; `persist.librehu.radio=on|off`
  force le choix. `system.prop` remet `vendor.rild.libpath=mtk-ril.so`, `vendor.rild.libargs=-d /dev/ttyC0` et
  `ro.telephony.sim.count=2`, que le system stock posait. A verifier sur une unite 4G : SIM, donnees, SMS, appels
  sortants. Appels entrants : le modem MediaTek attend l'accord du framework (`setCallIndication` de
  `vendor.mediatek.hardware.radio`), que la telephonie AOSP ne donne pas (meme cas que les GSI) ; VoLTE (IMS MediaTek)
  non gere.
- **Applis Jancar absentes** (`com.jancar.*`, `com.autochips.*`) : leurs fonctions passent par les applis LibreHU ;
  ce qu'aucune appli LibreHU ne couvre encore manquera.
- **Rotation et affichage** : l'ecran est en 1280 x 720 paysage sur le stock ; a verifier au premier demarrage.
- Le build passe (CI, 12/11/2026) ; essais du 12/11 arretes par le montage de `vendor` (fs_mgr) et la politique SELinux (corriges), le build corrige reste a essayer.

## Regles

- Rien n'est ecrit sous dm-verity et vbmeta n'est jamais desactive automatiquement :
  `fastboot --disable-verity --disable-verification flash vbmeta vbmeta.img` a la main.
- Ne jamais publier les donnees propres a l'unite : adresses MAC Bluetooth et Wi-Fi, numero de serie, certificat Apple
  MFi (donc ni `nvram`, `nvdata`, `proinfo` tels quels, ni `persist` / `metazone` sans verification). Les fichiers
  proprietaires Jancar / Autochips / MediaTek sont publies (depot vendor), verifies avant chaque ajout.

## Fluidité des applis LibreHU

Les applis LibreHU (Jetpack Compose) sont **précompilées en code natif** (`speed`) à la construction de la ROM
(`PRODUCT_DEXPREOPT_SPEED_APPS` dans `device.mk`, `LOCAL_DEX_PREOPT := nostripping` dans `librehu/Android.mk` : le dex
reste dans l'APK, la signature d'origine et les mises à jour dans `/data` restent valables), et `pm.dexopt.install=speed`
compile aussi les installations et mises à jour. Sans cela, Android 9 installe une appli hors Play Store en
`speed-profile`, qui sans profil vaut `verify` (pas de code natif), et ne compile en arrière-plan qu'appareil inactif et
en charge, ce qui n'arrive presque jamais sur un autoradio (source.android.com, *Package Manager configuration*). Sur la
ROM stock, LibreHU-service fait la même chose en root (Avancé → Tweaks → *Fluidité des applis LibreHU*).

## Licence

Copyright (C) 2026 les contributeurs de LibreHU.

Les fichiers de LibreHU sont sous **GNU AGPL v3 ou ulterieure** (`AGPL-3.0-or-later`, fichier [`LICENSE`](LICENSE)),
avec les [termes additionnels](LICENSE-ADDITIONAL-TERMS.md) de son article 7 : garder la mention « Basé sur LibreHU –
https://github.com/LibreHU » et marquer une version modifiee comme telle. Qui distribue une version modifiee doit en
donner le code source complet sous la meme licence. Les autres gardent leur licence :

| Quoi | Ou | Auteur | Licence |
|---|---|---|---|
| Fichiers de base de l'arbre (en-tete Apache-2.0 garde) | `Android.mk`, `AndroidProducts.mk`, `BoardConfig.mk`, `device.mk`, `lineage_ac8257_demo.mk`, `extract-files.sh`, `setup-makefiles.sh`, `vendorsetup.sh` | [twrpdtgen](https://github.com/twrpdtgen/twrpdtgen) (SebaUbuntu), The Android Open Source Project, The LineageOS Project | Apache-2.0 |
| Noyau stock (binaire de la mise a jour Jancar ; source : branche `autochips-gpl` du [depot du noyau](https://github.com/LibreHU/android_kernel_autochips_ac8257_4.9/tree/autochips-gpl)) | `prebuilt/` | Jancar, AutoChips, les auteurs de Linux | GPL-2.0 |
