/* M1 Plus: stock V1.36 AWTK's tk_sha256_init, tk_sha256_hash and tk_sha256_done, which V2.3's AWTK
 * lacks (M1PLUS_SHIMS in tools/m1plus.py). netupdate.c's netupdate_sha256 hands them a 128-byte
 * context and reads 32 bytes of digest back: Network Update's download and the App Store's zip are
 * checked against GitHub's SHA-256 with them. Plain FIPS 180-4 SHA-256, the M1's own C. */
typedef struct {
    unsigned h[8];
    unsigned long long bytes; /* hashed so far */
    unsigned char block[64];  /* the part block, bytes % 64 of it */
} sha256_t;
_Static_assert(sizeof(sha256_t) <= 128, "netupdate_sha256 allocates 128 bytes");

static const unsigned K[64] = {
    0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
    0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
    0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
    0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
    0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
    0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
    0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
    0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2,
};

static unsigned ror(unsigned x, int n) { return x >> n | x << (32 - n); }

static void sha256_block(sha256_t *s) {
    unsigned w[64], v[8];
    for (int i = 0; i < 16; ++i)
        w[i] = (unsigned)s->block[4 * i] << 24 | (unsigned)s->block[4 * i + 1] << 16 |
               (unsigned)s->block[4 * i + 2] << 8 | s->block[4 * i + 3];
    for (int i = 16; i < 64; ++i)
        w[i] = w[i - 16] + (ror(w[i - 15], 7) ^ ror(w[i - 15], 18) ^ w[i - 15] >> 3) + w[i - 7] +
               (ror(w[i - 2], 17) ^ ror(w[i - 2], 19) ^ w[i - 2] >> 10);
    for (int i = 0; i < 8; ++i) v[i] = s->h[i];
    for (int i = 0; i < 64; ++i) {
        unsigned t1 = v[7] + (ror(v[4], 6) ^ ror(v[4], 11) ^ ror(v[4], 25)) +
                      ((v[4] & v[5]) ^ (~v[4] & v[6])) + K[i] + w[i],
                 t2 = (ror(v[0], 2) ^ ror(v[0], 13) ^ ror(v[0], 22)) +
                      ((v[0] & v[1]) ^ (v[0] & v[2]) ^ (v[1] & v[2]));
        for (int j = 7; j > 0; --j) v[j] = v[j - 1];
        v[4] += t1;
        v[0] = t1 + t2;
    }
    for (int i = 0; i < 8; ++i) s->h[i] += v[i];
}

int tk_sha256_init(void *ctx) {
    static const unsigned h0[8] = { 0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
                                    0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19 };
    sha256_t *s = ctx;
    for (int i = 0; i < 8; ++i) s->h[i] = h0[i];
    s->bytes = 0;
    return 0; /* RET_OK */
}

int tk_sha256_hash(void *ctx, const void *data, unsigned n) {
    sha256_t *s = ctx;
    const unsigned char *p = data;
    while (n--) {
        s->block[s->bytes++ % 64] = *p++;
        if (!(s->bytes % 64)) sha256_block(s);
    }
    return 0;
}

/* The digest's 32 bytes in out; the bit count closes the last block, as FIPS 180-4 pads it. */
int tk_sha256_done(void *ctx, unsigned char *out) {
    sha256_t *s = ctx;
    unsigned long long bits = s->bytes * 8;
    static const unsigned char one = 0x80, zero = 0;
    tk_sha256_hash(s, &one, 1);
    while (s->bytes % 64 != 56) tk_sha256_hash(s, &zero, 1);
    for (int i = 7; i >= 0; --i) {
        unsigned char b = (unsigned char)(bits >> 8 * i);
        tk_sha256_hash(s, &b, 1);
    }
    for (int i = 0; i < 32; ++i) out[i] = (unsigned char)(s->h[i / 4] >> (24 - 8 * (i % 4)));
    return 0;
}
