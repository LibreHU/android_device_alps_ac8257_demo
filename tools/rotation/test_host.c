/* Host test of librehu_rotation.h (MetaZone reader and mode parser) with the libc.
 * cc -O2 -Wall -Wextra -o /tmp/lr_test tools/rotation/test_host.c && /tmp/lr_test [metazone.bin expected_angle]
 * Without arguments: synthetic MetaZone images (both copies, one copy broken, no data, bad value) and mode strings. */
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/ioctl.h>
#include <unistd.h>

static int lr_open(const char *p) { return open(p, O_RDONLY); }
static long lr_pread(int fd, void *b, long n, long off) { return pread(fd, b, n, off); }
static void lr_close(int fd) { close(fd); }
static long lr_ioctl(int fd, unsigned long req, void *arg) { return ioctl(fd, req, arg); }
#include "librehu_rotation.h"
static int (*keep_detect)(int *, int *, int *) __attribute__((unused)) = lr_detect;

static int fails;
#define CHECK(c, ...) do { if (!(c)) { fails++; printf("FAIL: " __VA_ARGS__); printf("\n"); } else printf("ok: " __VA_ARGS__), printf("\n"); } while (0)

static void put32(unsigned char *p, unsigned v) { p[0] = v; p[1] = v >> 8; p[2] = v >> 16; p[3] = v >> 24; }

/* MetaZone image like the real one: header at copy + 0x200, values at header + 0x200, 500 dwords */
static void make_copy(unsigned char *img, long base, int has, unsigned v, unsigned sig)
{
	unsigned char *hd = img + base + LR_MZ_HEADER;
	put32(hd, LR_MZ_VERSION);
	put32(hd + 4, sig);
	put32(hd + 8, 0x80000);
	put32(hd + 12, 0x200);
	put32(hd + 16, 500);
	unsigned char *e = hd + 0x200 + 10 * LR_MZ_ROTATION;
	e[1] = has ? 0x03 : 0x00;
	put32(e + 2, v);
}

static int run(const char *name, unsigned char *img)
{
	char path[] = "/tmp/lr_mz_XXXXXX";
	int fd = mkstemp(path);
	if (fd < 0 || write(fd, img, 0x100000) != 0x100000) { perror("tmp"); exit(2); }
	close(fd);
	int a = lr_mz_file(path);
	unlink(path);
	(void)name;
	return a;
}

int main(int argc, char **argv)
{
	if (argc == 3) {
		int a = lr_mz_file(argv[1]);
		CHECK(a == atoi(argv[2]), "%s: rotation %d (expected %s)", argv[1], a, argv[2]);
		return fails != 0;
	}
	unsigned char *img = calloc(1, 0x100000);
	memset(img, 0xff, 0x100000);
	make_copy(img, 0, 1, 90, LR_MZ_SIGNATURE);
	make_copy(img, LR_MZ_COPY_SIZE, 1, 90, LR_MZ_SIGNATURE);
	CHECK(run("both", img) == 90, "two good copies -> 90");
	make_copy(img, 0, 1, 0, 0x12345678);
	CHECK(run("copy0 bad", img) == 90, "copy 0 with a bad signature -> copy 1 (90)");
	make_copy(img, 0, 1, 0, LR_MZ_SIGNATURE);
	CHECK(run("copy0 zero", img) == 0, "copy 0 says 0 -> 0");
	make_copy(img, 0, 0, 0, LR_MZ_SIGNATURE);
	make_copy(img, LR_MZ_COPY_SIZE, 0, 0, LR_MZ_SIGNATURE);
	CHECK(run("no data", img) == -1, "no data flag in both copies -> -1");
	make_copy(img, 0, 1, 45, LR_MZ_SIGNATURE);
	CHECK(run("bad value", img) == -1, "value 45 -> -1");
	memset(img, 0xff, 0x100000);
	CHECK(run("erased", img) == -1, "erased partition -> -1");
	CHECK(lr_mz_file("/nonexistent/metazone") == -1, "missing partition -> -1");

	int w = 0, h = 0;
	CHECK(lr_parse_mode("U:720x1280p-0\n", 14, &w, &h) == 0 && w == 720 && h == 1280, "mode U:720x1280p-0");
	CHECK(lr_parse_mode("U:1024x600p-60\n", 15, &w, &h) == 0 && w == 1024 && h == 600, "mode U:1024x600p-60");
	CHECK(lr_parse_mode("garbage", 7, &w, &h) == -1, "mode garbage -> -1");
	CHECK(lr_parse_mode("U:x600", 6, &w, &h) == -1, "mode without width -> -1");
	printf("%s\n", fails ? "FAILED" : "ALL OK");
	return fails != 0;
}
