#!/bin/bash
#
# Copyright (C) 2026 LibreHU
# SPDX-License-Identifier: AGPL-3.0-or-later
#
# Test de tools/flashable/odm-sepolicy.sh (politique ODM sourcée par update-binary), sans le vendor de l'unite (jamais
# publie) : regles generees depuis un extrait de politique au format du stock, puis compilees par secilc avec les memes
# options que l'init d'Android 9 a 14 (init/selinux.cpp : -m -M true -G -N) dans une politique minimale : une regle mal
# formee ferait echouer la compilation de l'init, donc le demarrage.
#   tools/ci/test_odm_sepolicy.sh        (secilc requis : paquet secilc)
set -e

MY_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
. "$MY_DIR/../flashable/odm-sepolicy.sh"
command -v secilc >/dev/null || { echo "secilc manquant (paquet secilc)" >&2; exit 1; }
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
mkdir "$T/vendor" "$T/empty" "$T/plain"

# Lignes au format exact du stock. plat_pub_versioned.cil : types et attributs versionnes de la politique systeme de
# l'epoque (dont un nom avec tiret, un nom que LineageOS relie deja, un attribut sans type)
cat > "$T/vendor/plat_pub_versioned.cil" <<'EOF'
(typeattribute hal_backcar_daemon_28_0)
(typeattribute guiext-server_28_0)
(typeattribute surfaceflinger_28_0)
(typeattribute priv_app_28_0)
(typeattribute base_typeattr_1_28_0)
(type hal_backcar_daemon)
(type guiext-server)
(type surfaceflinger)
(type priv_app)
(type i2c_device)
EOF
# vendor_sepolicy.cil : attribut et types sources, classes file / dir / chr_file, regle sans ioctl, autres cibles
cat > "$T/vendor/vendor_sepolicy.cil" <<'EOF'
(type proc_ged)
(roletype object_r proc_ged)
(type proc_lk_env)
(roletype object_r proc_lk_env)
(type carplay_perf)
(roletype object_r carplay_perf)
(type mfi_auth_device)
(roletype object_r mfi_auth_device)
(type backcar_device)
(roletype object_r backcar_device)
(allow hal_backcar_daemon_28_0 backcar_device (chr_file (ioctl read open)))
(allow appdomain proc_ged (file (ioctl read write getattr open)))
(allow hal_graphics_composer_default proc_ged (file (ioctl read open)))
(allow surfaceflinger_28_0 proc_ged (file (ioctl read write getattr open)))
(allow surfaceflinger_28_0 proc_ged (dir (ioctl read getattr search open)))
(allow surfaceflinger_28_0 proc_ged (chr_file (ioctl read getattr open)))
(allow ged_srv proc_ged (file (read open)))
(allow guiext-server_28_0 proc_lk_env (file (ioctl read open)))
(allow surfaceflinger_28_0 carplay_perf (file (ioctl read write open)))
(allow hal_graphics_composer_default proc_gpulog (file (ioctl read open)))
EOF

cat > "$T/names" <<EOF
(typeattributeset hal_backcar_daemon_28_0 (hal_backcar_daemon))
(typeattributeset guiext-server_28_0 (guiext-server))
(typeattributeset surfaceflinger_28_0 (surfaceflinger))
(typeattributeset priv_app_28_0 (priv_app))
EOF
cat > "$T/ioctls" <<EOF
(allowx appdomain proc_ged (ioctl file ((range 0x6700 0x670c) (range 0x6764 0x6769))))
(allowx hal_graphics_composer_default proc_ged (ioctl file ((range 0x6700 0x670c) (range 0x6764 0x6769))))
(allowx surfaceflinger_28_0 proc_ged (ioctl file ((range 0x6700 0x670c) (range 0x6764 0x6769))))
(allowx guiext-server_28_0 proc_lk_env (ioctl file ((range 0x6501 0x6504))))
(allowx surfaceflinger_28_0 carplay_perf (ioctl file ((range 0x6701 0x670f))))
EOF
cat > "$T/apps" <<EOF
(allow priv_app_28_0 mfi_auth_device (chr_file (ioctl read write getattr open)))
(allow priv_app_28_0 i2c_device (chr_file (ioctl read write getattr open)))
EOF
odm_cil "$T/vendor" > "$T/odm10.cil"
odm_cil "$T/vendor" 9 > "$T/odm9.cil"
diff -u <(cat "$T/names" "$T/ioctls" "$T/apps") <(grep -v '^;' "$T/odm10.cil")
diff -u <(cat "$T/names" "$T/apps") <(grep -v '^;' "$T/odm9.cil")
# Premiere ligne : la marque que cherche l'installateur
[ "$(head -n 1 "$T/odm10.cil")" = "$ODM_SEPOLICY_MARK" ] && [ "$(head -n 1 "$T/odm9.cil")" = "$ODM_SEPOLICY_MARK" ]

# Rien a completer : rien n'est ecrit
echo '(type vendor_only)' > "$T/plain/vendor_sepolicy.cil"
odm_cil "$T/plain" > "$T/none.cil"
[ ! -s "$T/none.cil" ]
# Vendor illisible : code 1
! odm_cil "$T/empty" >/dev/null

# Politique minimale (MLS comme Android) avec les sources et les cibles du test ; surfaceflinger et priv_app sont aussi
# declares et relies par le systeme, comme dans LineageOS
cat > "$T/base.cil" <<'EOF'
(class file (ioctl read write getattr open))
(class dir (ioctl read getattr search open))
(class chr_file (ioctl read write getattr open))
(classorder (file dir chr_file))
(sid kernel)
(sidorder (kernel))
(mls true)
(handleunknown allow)
(sensitivity s0)
(sensitivityorder (s0))
(category c0)
(categoryorder (c0))
(sensitivitycategory s0 (c0))
(user u)
(role r)
(userrole u r)
(userlevel u (s0))
(userrange u ((s0) (s0)))
(type kernel_t)
(roletype r kernel_t)
(role object_r)
(sidcontext kernel (u r kernel_t ((s0) (s0))))
(typeattribute appdomain)
(type platform_app)
(roletype r platform_app)
(typeattributeset appdomain (platform_app))
(type hal_graphics_composer_default)
(roletype r hal_graphics_composer_default)
(type surfaceflinger)
(roletype r surfaceflinger)
(typeattribute surfaceflinger_28_0)
(typeattributeset surfaceflinger_28_0 (surfaceflinger))
(type priv_app)
(roletype r priv_app)
(typeattribute priv_app_28_0)
(typeattributeset priv_app_28_0 (priv_app))
(type ged_srv)
(roletype r ged_srv)
(type proc_gpulog)
(roletype object_r proc_gpulog)
(allow kernel_t self (file (read)))
EOF
for v in 9 10; do
	secilc "$T/base.cil" -m -M true -G -N -c 30 -o "$T/policy$v" -f /dev/null "$T/vendor/plat_pub_versioned.cil" \
		"$T/vendor/vendor_sepolicy.cil" "$T/odm$v.cil"
done
echo "odm-sepolicy: OK ($(grep -c '^(' "$T/odm10.cil") rules, compiled by secilc)"
