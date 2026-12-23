# LibreHU - politique SELinux ODM des ROM Android 9 et plus sur le vendor stock (Android 9) de l'UJC201.
# Sourcé par update-binary (zip de la ROM) et par la CI, qui compile son résultat.
#
# L'init compile au démarrage la politique du système (plateforme + correspondance des noms 28.0), celle du vendor, puis
# /odm/etc/selinux/odm_sepolicy.cil s'il existe (init/selinux.cpp, Android 9 à 14). Ce fichier est généré ici depuis la
# politique du vendor installé : chaque nom qu'il emploie existe donc dans la politique compilée au démarrage.
#
# odm_cil DOSSIER [9] : écrit la politique ODM complète sur la sortie standard ; DOSSIER = /vendor/etc/selinux ; « 9 » =
# ROM Android 9 (sans la partie ioctl, inutile). N'écrit rien si le vendor n'a rien à compléter.
# Retour : 0, ou 1 si la politique du vendor est illisible.

# Première ligne du fichier : elle dit qu'il est de LibreHU. Texte gardé tel quel, les zips déjà publiés le cherchent.
ODM_SEPOLICY_MARK="; LibreHU: GED ioctls (/proc/ged) allowed again under Android 10+"

# --- 1. Noms des domaines et des fichiers de Jancar et MediaTek.
# Dans la politique vendor, les règles qui citent un type de la politique système de l'époque passent par un attribut
# versionné (hal_backcar_daemon_28_0), que la correspondance 28.0 du système relie au type. Le système stock contient des
# types de Jancar et de MediaTek (caméra de recul, vue 360, logo, iAP, services...) ; LineageOS ne les connaît pas, ses
# attributs restent vides : plus de mille règles du vendor ne s'appliquent à rien et tout ce que font ces services est
# refusé (en permissif : journalisé). Le vendor déclare lui-même ces types (plat_pub_versioned.cil) : on relie chaque
# attribut au type du même nom. Sans effet pour les noms que LineageOS relie déjà.
vendor_names_cil() {
	awk '
	$1 == "(type" && NF == 2 { types[substr($2, 1, length($2) - 1)] = 1 }
	$1 == "(typeattribute" && NF == 2 {
		a = substr($2, 1, length($2) - 1); t = a
		if (sub(/_[0-9]+_[0-9]+$/, "", t) && !(t in attr)) { attr[t] = a; order[++n] = t }
	}
	END { for (i = 1; i <= n; i++) if (order[i] in types) print "(typeattributeset " attr[order[i]] " (" order[i] "))" }
	' "$@"
}

# --- 2. ioctl des fichiers /proc des pilotes MediaTek (Android 10 et plus).
# La politique vendor stock les autorise par des règles simples « (allow X proc_ged (file (ioctl ...))) », sans liste
# d'ioctl : sous Android 9, toutes passent. Android 10 ajoute pour TOUS les domaines et TOUS les fichiers
#   allowxperm domain { file_type fs_type domain dev_type }:{ dir notdevfile_class_set blk_file } ioctl { FIOCLEX FIONCLEX };
# (system/sepolicy/public/domain.te, LineageOS 17.1 à 21.0) : dès qu'une règle allowxperm existe pour un triplet
# source / cible / classe, seuls les ioctl listés passent. Les commandes GED (envoyées à chaque image par gralloc,
# hwcomposer, libged des applis, mediacodec, bootanimation) sont alors refusées : en permissif, journalisées, des
# milliers par minute, assez pour faire tourner logcat et dmesg en quelques minutes.
# Pour chaque source à laquelle la politique vendor donne « ioctl » sur le fichier (classe file) : une règle allowx des
# commandes du pilote, soit exactement ce que le vendor voulait permettre. Les classes dir / chr_file d'autres règles ne
# sont pas reprises : chr_file n'est pas sous liste blanche (ajouter une règle l'y mettrait), et ce sont des fichiers.
# proc_ioctl_cil VENDOR_CIL TYPE COMMANDES
proc_ioctl_cil() {
	sed -n 's/^(allow \([A-Za-z0-9_-]*\) '"$2"' (file (\([a-z_ ]*\))))$/\1 \2/p' "$1" \
		| awk -v t="$2" -v c="$3" '{ for (i = 2; i <= NF; i++) if ($i == "ioctl" && !seen[$1]++) {
			print "(allowx " $1 " " t " (ioctl file (" c ")))"; break } }'
}
# Commandes des pilotes, identiques dans les noyaux 4.9 et 4.19 :
ged_odm_cil() {
	# /proc/ged (gpu/ged/include/ged_bridge_id.h) : type 'g' = 0x67, 0 à 12 et 100 à 105
	proc_ioctl_cil "$1" proc_ged "(range 0x6700 0x670c) (range 0x6764 0x6769)"
	# /proc/lk_env (include/mt-plat/mtk_sysenv.h) : type 'e' = 0x65, 1 à 4
	proc_ioctl_cil "$1" proc_lk_env "(range 0x6501 0x6504)"
	# /proc/perfmgr/perf_ioctl (performance/perf_ioctl/perf_ioctl.h) : type 'g', 1 à 15
	proc_ioctl_cil "$1" carplay_perf "(range 0x6701 0x670f)"
}

# --- 3. Périphériques des applis LibreHU (applis privilégiées du système : domaine priv_app), à la place des applis
# Jancar signées par la plateforme : puce MFi (CarPlay), radio FM, liaison série du MCU et du boîtier CAN, bus I2C du
# processeur audio. Les droits Unix des nœuds s'appliquent en plus. Un nom absent du vendor : pas de règle.
apps_odm_cil() {
	awk '
	$1 == "(type" && NF == 2 { types[substr($2, 1, length($2) - 1)] = 1 }
	$1 == "(typeattribute" && NF == 2 && $2 ~ /^priv_app_[0-9]+_[0-9]+\)$/ { app = substr($2, 1, length($2) - 1) }
	END {
		if (app == "") exit
		n = split("mfi_auth_device fm_device ttyS_device i2c_device", dev, " ")
		for (i = 1; i <= n; i++) if (dev[i] in types)
			print "(allow " app " " dev[i] " (chr_file (ioctl read write getattr open)))"
	}' "$@"
}

odm_cil() {
	[ -r "$1/vendor_sepolicy.cil" ] || return 1
	_f="$1/vendor_sepolicy.cil"
	[ -r "$1/plat_pub_versioned.cil" ] && _f="$1/plat_pub_versioned.cil $_f"
	_o=$(vendor_names_cil $_f; [ "$2" = 9 ] || ged_odm_cil "$1/vendor_sepolicy.cil"; apps_odm_cil $_f)
	[ -n "$_o" ] || return 0
	# un echo qui échoue (disque plein) laisserait un fichier tronqué : code d'erreur
	echo "$ODM_SEPOLICY_MARK" \
		&& echo "; and names, ioctls and devices of the vendor policy, see tools/flashable/odm-sepolicy.sh (generated)" \
		&& echo "$_o"
}
