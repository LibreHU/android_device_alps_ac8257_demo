/* librehu_rotation - Autochips head units (AC8257: Jancar UJC201 and variants; AC8227L: Jancar JCAC10003 and
 * variants): rotation of the panel, for TWRP and LineageOS.
 *
 * Usage: librehu_rotation [-p property] [-d default]
 *   prints "<angle> <source> <width>x<height>" (source: metazone, shape or default);
 *   -p: also sets the property to the angle (TWRP: persist.twrp.rotation, LineageOS: ro.librehu.display_rotation);
 *   -d: angle when neither the MetaZone nor the framebuffer answers (0, 90, 180 or 270; 90 if not given, AC8227L: 0).
 * Read only: opens the metazone partition and the framebuffer for reading, writes nothing to them.
 * Log: one line in the kernel log (dmesg | grep librehu_rotation).
 * How the angle is chosen: librehu_rotation.h. Static, no libc (aarch64 or 32-bit ARM syscalls), like touchfix:
 * build.sh (aarch64) or build.sh arm (AC8227L).
 */
#define LR_NOLIBC
#include "librehu_rotation.h"

typedef unsigned short u16;

static long sys5(long n, long a, long b, long c, long d) { return lr_sys(n, a, b, c, d); }
#if defined(__aarch64__)
#define SYS_openat 56
#define SYS_close 57
#define SYS_read 63
#define SYS_write 64
#define SYS_socket 198
#define SYS_connect 203
#define SYS_exit 93
#else
#define SYS_openat 322
#define SYS_close 6
#define SYS_read 3
#define SYS_write 4
#define SYS_socket 281
#define SYS_connect 283
#define SYS_exit 1
#endif

static int slen(const char *s) { int n = 0; while (s[n]) n++; return n; }
static char *pstr(char *o, const char *s) { while (*s) *o++ = *s++; return o; }
static char *pnum(char *o, int v)
{
	char t[12];
	int k = 0;
	if (v < 0) { *o++ = '-'; v = -v; }
	do { t[k++] = '0' + v % 10; v /= 10; } while (v);
	while (k) *o++ = t[--k];
	return o;
}
static int streq(const char *a, const char *b) { while (*a && *a == *b) { a++; b++; } return *a == *b; }

/* init property service, protocol PROP_MSG_SETPROP2 (Android 8+), same code as touchfix. 0 = set. */
static int setprop(const char *k, const char *v, int vl)
{
	int fd = (int)sys5(SYS_socket, 1 /* AF_UNIX */, 1 /* SOCK_STREAM */ | 02000000 /* CLOEXEC */, 0, 0);
	if (fd < 0)
		return -1;
	struct { u16 fam; char path[108]; } sa;
	const char *sp = "/dev/socket/property_service";
	int i = 0;
	sa.fam = 1;
	for (; sp[i]; i++) sa.path[i] = sp[i];
	sa.path[i] = 0;
	if (sys5(SYS_connect, fd, (long)&sa, 2 + i + 1, 0) < 0) {
		sys5(SYS_close, fd, 0, 0, 0);
		return -1;
	}
	unsigned char m[160];
	int n = 0, kl = slen(k);
	lr_u32 w;
	if (kl > 100 || vl > 40) {
		sys5(SYS_close, fd, 0, 0, 0);
		return -1;
	}
	w = 0x00020001;
	for (int j = 0; j < 4; j++) m[n++] = ((unsigned char *)&w)[j];
	w = (lr_u32)kl;
	for (int j = 0; j < 4; j++) m[n++] = ((unsigned char *)&w)[j];
	for (int j = 0; j < kl; j++) m[n++] = k[j];
	w = (lr_u32)vl;
	for (int j = 0; j < 4; j++) m[n++] = ((unsigned char *)&w)[j];
	for (int j = 0; j < vl; j++) m[n++] = v[j];
	int r = -1;
	if (sys5(SYS_write, fd, (long)m, n, 0) == n)
		sys5(SYS_read, fd, (long)&r, 4, 0);
	sys5(SYS_close, fd, 0, 0, 0);
	return r;
}

static void out(int fd, const char *s, int n) { if (fd >= 0) sys5(SYS_write, fd, (long)s, n, 0); }

void start_c(long *sp)
{
	int argc = (int)sp[0];
	char **argv = (char **)(sp + 1);
	const char *prop = 0;
	int src, w, h, a, set = 1, def = 90;
	char line[160], *o, val[8], *vo;

	for (int i = 1; i < argc; i++) {
		if (streq(argv[i], "-p") && i + 1 < argc)
			prop = argv[++i];
		else if (streq(argv[i], "-d") && i + 1 < argc) {
			const char *d = argv[++i];
			int v = 0;
			while (*d >= '0' && *d <= '9' && v < 1000)
				v = v * 10 + (*d++ - '0');
			if (!*d && lr_valid_angle(v))
				def = v;
		}
	}

	a = lr_detect_def(def, &src, &w, &h);
	vo = pnum(val, a);
	if (prop)
		set = setprop(prop, val, (int)(vo - val));

	o = line;
	o = pnum(o, a);
	o = pstr(o, src == LR_SRC_METAZONE ? " metazone " : src == LR_SRC_SHAPE ? " shape " : " default ");
	o = pnum(o, w);
	*o++ = 'x';
	o = pnum(o, h);
	*o++ = '\n';
	out(1, line, (int)(o - line));

	o = pstr(line, "<6>librehu_rotation: ");
	o = pnum(o, a);
	o = pstr(o, src == LR_SRC_METAZONE ? " (metazone" : src == LR_SRC_SHAPE ? " (panel shape" : " (default");
	o = pstr(o, ", screen ");
	o = pnum(o, w);
	*o++ = 'x';
	o = pnum(o, h);
	*o++ = ')';
	if (prop) {
		o = pstr(o, set == 0 ? ", set " : ", NOT set ");
		o = pstr(o, prop);
	}
	*o++ = '\n';
	int k = (int)sys5(SYS_openat, -100, (long)"/dev/kmsg", 1 /* O_WRONLY */ | 02000000, 0);
	out(k, line, (int)(o - line));
	if (k >= 0)
		sys5(SYS_close, k, 0, 0, 0);

	sys5(SYS_exit, (prop && set != 0) ? 1 : 0, 0, 0, 0);
}

#if defined(__aarch64__)
__attribute__((naked)) void _start(void) { asm volatile("mov x0, sp\n bl start_c\n mov x8,#93\n svc 0"); }
#else
__attribute__((naked)) void _start(void) { asm volatile("mov r0, sp\n bl start_c\n mov r7, #1\n svc 0"); }
#endif
