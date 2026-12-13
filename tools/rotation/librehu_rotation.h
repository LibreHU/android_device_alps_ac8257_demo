/* librehu_rotation.h - rotation of the panel of an Autochips head unit: AC8257 (Jancar UJC201 and its variants) and
 * AC8227L (Jancar JCAC10003 and its variants; same MetaZone format, checked on a JCAC10003 V1.1.21R7 dump).
 *
 * Shared by tools/rotation/librehu_rotation.c (TWRP and LineageOS, sets the rotation property at boot),
 * tools/touchfix (TWRP touch remap) and the boot menu. No libc: the includer gives the I/O
 * (lr_open, lr_pread, lr_close, lr_ioctl) or defines LR_NOLIBC to get raw syscalls (aarch64 or 32-bit ARM EABI).
 *
 * Order (the first answer wins):
 *  1. MetaZone dword 0x10033, the rotation the Jancar factory settings store for the unit, in degrees. The stock
 *     firmware uses it the same way: /vendor/bin/rotationd reads it at post-fs and sets persist.sf.hwrotation.
 *     Read from the raw "metazone" partition, read only: 2 copies of 512 KiB, header TMetaZone at copy + 0x200
 *     (version 0x00020000, signature 0xabcdef01), dword i = 10 bytes at header + dwValueOffset + 10 * i,
 *     byte 1 bit 0 = has data, bytes 2..5 = value (kernel drivers/misc/autochips/metazone/metazone_drv.c).
 *  2. Shape of the panel: portrait framebuffer (720 x 1280 mounted sideways) = 90, landscape (1024 x 600) = 0.
 *  3. The default of the includer: lr_detect() = 90, the rotation of the first LibreHU units (AC8257, 720 x 1280);
 *     lr_detect_def() takes another one (AC8227L: 0, its panels are 1024 x 600 landscape).
 */
#ifndef LIBREHU_ROTATION_H
#define LIBREHU_ROTATION_H

typedef unsigned int lr_u32;

#ifdef LR_NOLIBC
#if defined(__aarch64__)
static long lr_sys(long n, long a, long b, long c, long d)
{
	register long x8 asm("x8") = n, x0 asm("x0") = a, x1 asm("x1") = b, x2 asm("x2") = c, x3 asm("x3") = d;
	asm volatile("svc 0" : "+r"(x0) : "r"(x8), "r"(x1), "r"(x2), "r"(x3) : "memory");
	return x0;
}
static int lr_open(const char *p) { return (int)lr_sys(56 /* openat */, -100 /* AT_FDCWD */, (long)p, 0 /* O_RDONLY */, 0); }
static long lr_pread(int fd, void *b, long n, long off) { return lr_sys(67 /* pread64 */, fd, (long)b, n, off); }
static void lr_close(int fd) { lr_sys(57 /* close */, fd, 0, 0, 0); }
static long lr_ioctl(int fd, unsigned long req, void *arg) { return lr_sys(29 /* ioctl */, fd, (long)req, (long)arg, 0); }
#elif defined(__arm__)
/* 32-bit ARM EABI (AC8227L): number in r7, build in ARM state (-marm: r7 is the frame pointer in Thumb state) */
static long lr_sys(long n, long a, long b, long c, long d)
{
	register long r7 asm("r7") = n, r0 asm("r0") = a, r1 asm("r1") = b, r2 asm("r2") = c, r3 asm("r3") = d;
	asm volatile("svc 0" : "+r"(r0) : "r"(r7), "r"(r1), "r"(r2), "r"(r3) : "memory");
	return r0;
}
static int lr_open(const char *p) { return (int)lr_sys(322 /* openat */, -100 /* AT_FDCWD */, (long)p, 0 /* O_RDONLY */, 0); }
/* pread64 takes its 64-bit offset in an aligned register pair (r4 / r5): lseek + read instead (offsets < 2 GiB) */
static long lr_pread(int fd, void *b, long n, long off)
{
	if (lr_sys(19 /* lseek */, fd, off, 0 /* SEEK_SET */, 0) != off)
		return -1;
	return lr_sys(3 /* read */, fd, (long)b, n, 0);
}
static void lr_close(int fd) { lr_sys(6 /* close */, fd, 0, 0, 0); }
static long lr_ioctl(int fd, unsigned long req, void *arg) { return lr_sys(54 /* ioctl */, fd, (long)req, (long)arg, 0); }
#else
#error "LR_NOLIBC: aarch64 or 32-bit ARM only"
#endif
#endif

#define LR_SRC_METAZONE 1
#define LR_SRC_SHAPE 2
#define LR_SRC_DEFAULT 3

#define LR_MZ_COPY_SIZE 0x80000L
#define LR_MZ_HEADER 0x200
#define LR_MZ_SIGNATURE 0xabcdef01u
#define LR_MZ_VERSION 0x00020000u
#define LR_MZ_ROTATION 0x33 /* dword 0x10033 */

static const char *const lr_mz_paths[] = {
	"/dev/block/platform/bootdevice/by-name/metazone",
	"/dev/block/by-name/metazone",
	"/dev/block/platform/bootdevice/by-name/METAZONE",
	"/dev/block/platform/soc/11230000.mmc/by-name/METAZONE", /* AC8227L (partition name in capitals) */
	"/dev/block/by-name/METAZONE",
	0,
};

static lr_u32 lr_le32(const unsigned char *p)
{
	return (lr_u32)p[0] | ((lr_u32)p[1] << 8) | ((lr_u32)p[2] << 16) | ((lr_u32)p[3] << 24);
}

static int lr_valid_angle(long a)
{
	return a == 0 || a == 90 || a == 180 || a == 270;
}

/* Rotation stored in one copy of the MetaZone, or -1 (bad header, no data, value not 0 / 90 / 180 / 270). */
static int lr_mz_copy(int fd, long base)
{
	unsigned char h[40], e[10];
	lr_u32 size, voff, vnum, v;

	if (lr_pread(fd, h, sizeof h, base + LR_MZ_HEADER) != (long)sizeof h)
		return -1;
	if (lr_le32(h + 4) != LR_MZ_SIGNATURE || lr_le32(h) != LR_MZ_VERSION)
		return -1;
	size = lr_le32(h + 8);
	voff = lr_le32(h + 12);
	vnum = lr_le32(h + 16);
	/* kernel MTZ_InitWritableZone: dwDataSize <= METAZONE_SIZE_MAX (0x80000); the dword must stay inside the copy */
	if (vnum <= LR_MZ_ROTATION || size > LR_MZ_COPY_SIZE || voff > size ||
	    LR_MZ_HEADER + voff + 10u * (LR_MZ_ROTATION + 1) > LR_MZ_COPY_SIZE)
		return -1;
	if (lr_pread(fd, e, sizeof e, base + LR_MZ_HEADER + voff + 10L * LR_MZ_ROTATION) != (long)sizeof e)
		return -1;
	if (e[1] == 0xff || !(e[1] & 1))
		return -1;
	v = lr_le32(e + 2);
	return lr_valid_angle(v) ? (int)v : -1;
}

/* Rotation of the MetaZone partition at path (first good copy), or -1. */
static int lr_mz_file(const char *path)
{
	int fd = lr_open(path), a;

	if (fd < 0)
		return -1;
	a = lr_mz_copy(fd, 0);
	if (a < 0)
		a = lr_mz_copy(fd, LR_MZ_COPY_SIZE);
	lr_close(fd);
	return a;
}

static int lr_metazone(void)
{
	for (int i = 0; lr_mz_paths[i]; i++) {
		int a = lr_mz_file(lr_mz_paths[i]);
		if (a >= 0)
			return a;
	}
	return -1;
}

/* Size of the framebuffer: "U:720x1280p-0" in /sys/class/graphics/fb0/modes, else FBIOGET_VSCREENINFO. */
static int lr_parse_mode(const char *s, long n, int *w, int *h)
{
	long i = 0;
	int a = 0, b = 0;

	while (i < n && s[i] != ':')
		i++;
	if (++i >= n || s[i] < '0' || s[i] > '9')
		return -1;
	while (i < n && s[i] >= '0' && s[i] <= '9')
		a = a * 10 + (s[i++] - '0');
	if (i >= n || s[i++] != 'x' || i >= n || s[i] < '0' || s[i] > '9')
		return -1;
	while (i < n && s[i] >= '0' && s[i] <= '9')
		b = b * 10 + (s[i++] - '0');
	if (a <= 0 || b <= 0)
		return -1;
	*w = a;
	*h = b;
	return 0;
}

static int lr_screen(int *w, int *h)
{
	static const char *const fbs[] = { "/dev/graphics/fb0", "/dev/fb0", 0 };
	char s[64];
	int fd = lr_open("/sys/class/graphics/fb0/modes");

	if (fd >= 0) {
		long n = lr_pread(fd, s, sizeof s - 1, 0);
		lr_close(fd);
		if (n > 0 && lr_parse_mode(s, n, w, h) == 0)
			return 0;
	}
	for (int i = 0; fbs[i]; i++) {
		lr_u32 var[40]; /* struct fb_var_screeninfo: xres, yres first */
		fd = lr_open(fbs[i]);
		if (fd < 0)
			continue;
		var[0] = var[1] = 0;
		long r = lr_ioctl(fd, 0x4600 /* FBIOGET_VSCREENINFO */, var);
		lr_close(fd);
		if (r == 0 && var[0] > 0 && var[1] > 0) {
			*w = (int)var[0];
			*h = (int)var[1];
			return 0;
		}
	}
	return -1;
}

/* Rotation to use (0 / 90 / 180 / 270); *src = LR_SRC_*, *w / *h = framebuffer size (0 if unknown); def when neither
 * the MetaZone nor the framebuffer answers. */
static __attribute__((unused)) int lr_detect_def(int def, int *src, int *w, int *h)
{
	int a = lr_metazone();

	*w = *h = 0;
	lr_screen(w, h);
	if (a >= 0) {
		*src = LR_SRC_METAZONE;
		return a;
	}
	if (*w > 0 && *h > 0) {
		*src = LR_SRC_SHAPE;
		return *h > *w ? 90 : 0;
	}
	*src = LR_SRC_DEFAULT;
	return def;
}

static __attribute__((unused)) int lr_detect(int *src, int *w, int *h)
{
	return lr_detect_def(90, src, w, h);
}

#endif
